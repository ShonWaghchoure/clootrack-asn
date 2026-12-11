"""Idempotent persistence of classifications for a review."""

from __future__ import annotations

from django.db import transaction

from reviews.llm.schemas import LabelOut
from reviews.models import Review, ReviewClassification
from reviews.services.sentiment import normalize_sentiment
from reviews.services.theme_discovery import ThemeRegistry


@transaction.atomic
def persist_none(review: Review) -> ReviewClassification:
    """Ensure exactly one NONE classification; remove ordinary labels if present."""
    review.classifications.filter(is_none=False).delete()
    obj, _created = ReviewClassification.objects.get_or_create(
        review=review,
        is_none=True,
        defaults={
            "theme": None,
            "sub_theme": None,
            "sentiment": ReviewClassification.Sentiment.NEUTRAL,
        },
    )
    return obj


@transaction.atomic
def persist_labels(
    review: Review,
    labels: list[LabelOut],
    registry: ThemeRegistry,
) -> list[ReviewClassification]:
    """Replace prior labels for this review with the validated set (idempotent).

    Strategy: delete existing classifications for the review, then insert the new
    set. Safe under retry because the final state matches the latest successful
    classification result for that review.
    """
    if not labels:
        return [persist_none(review)]

    # Drop NONE if we now have real labels
    review.classifications.all().delete()

    created: list[ReviewClassification] = []
    seen: set[tuple[int, int | None]] = set()
    for label in labels:
        sentiment = normalize_sentiment(label.sentiment)
        resolved = registry.resolve(label.theme, label.sub_theme or None)
        key = (resolved.theme.id, resolved.sub_theme.id if resolved.sub_theme else None)
        if key in seen:
            continue
        seen.add(key)
        obj = ReviewClassification(
            review=review,
            theme=resolved.theme,
            sub_theme=resolved.sub_theme,
            sentiment=sentiment,
            is_none=False,
        )
        obj.save()
        created.append(obj)
    if not created:
        return [persist_none(review)]
    return created
