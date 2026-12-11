"""Batch/job orchestration for review classification."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Iterable

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from reviews.llm.base import (
    ClassificationProvider,
    ProviderError,
    get_classification_provider,
)
from reviews.llm.fallback import FallbackProvider
from reviews.llm.schemas import ReviewLabelsOut, parse_batch_payload
from reviews.models import ProcessingJob, Review, ReviewClassification
from reviews.services.none_filter import is_unclassifiable
from reviews.services.persistence import persist_labels, persist_none
from reviews.services.theme_discovery import ThemeRegistry

logger = logging.getLogger(__name__)


def _chunks(items: list, size: int) -> Iterable[list]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def _review_payload(review: Review) -> dict[str, str]:
    return {
        "review_id": review.external_id,
        "review_text": review.review_text,
        "rating": str(review.rating),
    }


def classify_review_locally_none(review: Review) -> bool:
    """If text is unclassifiable, persist NONE and return True."""
    if is_unclassifiable(review.review_text):
        persist_none(review)
        return True
    return False


def apply_provider_results(
    reviews_by_id: dict[str, Review],
    results: list[ReviewLabelsOut],
    registry: ThemeRegistry,
) -> int:
    """Persist provider results; return classification row count written."""
    written = 0
    for item in results:
        review = reviews_by_id.get(item.review_id)
        if review is None:
            logger.warning("Provider returned unknown review_id=%s", item.review_id)
            continue
        if not item.labels:
            persist_none(review)
            written += 1
            continue
        rows = persist_labels(review, item.labels, registry)
        written += len(rows)
    return written


def classify_batch_with_provider(
    reviews: list[Review],
    provider: ClassificationProvider,
    registry: ThemeRegistry,
    *,
    fallback: ClassificationProvider | None = None,
) -> tuple[int, list[str]]:
    """Classify one batch. On provider failure, use fallback for the batch.

    Returns (classifications_written, error_notes).
    """
    if not reviews:
        return 0, []

    by_id = {r.external_id: r for r in reviews}
    payload = [_review_payload(r) for r in reviews]
    errors: list[str] = []
    fallback = fallback or FallbackProvider()

    try:
        batch_out = provider.classify_batch(payload)
    except ProviderError as exc:
        logger.exception("Provider %s failed for batch of %s: %s", provider.name, len(reviews), exc)
        errors.append(f"{provider.name} batch error: {exc}")
        batch_out = fallback.classify_batch(payload)

    # Ensure every review in the batch appears; missing → fallback single
    returned_ids = {r.review_id for r in batch_out.results}
    missing = [r for r in reviews if r.external_id not in returned_ids]
    if missing:
        extra = fallback.classify_batch([_review_payload(r) for r in missing])
        batch_out = parse_batch_payload(
            {
                "results": [r.model_dump() for r in batch_out.results]
                + [r.model_dump() for r in extra.results]
            }
        )

    written = apply_provider_results(by_id, batch_out.results, registry)
    return written, errors


def reviews_needing_classification(job: ProcessingJob) -> list[Review]:
    """Idempotent selection: reviews with zero classification rows."""
    classified_ids = (
        ReviewClassification.objects.filter(review__job=job)
        .values_list("review_id", flat=True)
        .distinct()
    )
    return list(job.reviews.exclude(id__in=classified_ids).order_by("id"))


@transaction.atomic
def claim_job(job_id: int | None = None) -> ProcessingJob | None:
    """Atomically claim pending work or reclaim a stale worker lease."""
    now = timezone.now()
    stale_before = now - timedelta(
        seconds=int(getattr(settings, "CLASSIFY_STALE_AFTER_SECONDS", 900))
    )
    stale_processing = Q(
        status=ProcessingJob.Status.PROCESSING,
        updated_at__lt=stale_before,
    )
    claimable = Q(status=ProcessingJob.Status.PENDING) | stale_processing

    if job_id is not None:
        job = ProcessingJob.objects.select_for_update().filter(pk=job_id).first()
        if job is None:
            return None
        claimable |= Q(status=ProcessingJob.Status.FAILED)
        if not ProcessingJob.objects.filter(pk=job_id).filter(claimable).exists():
            return None
    else:
        job = (
            ProcessingJob.objects.select_for_update()
            .filter(claimable)
            .order_by("created_at")
            .first()
        )
        if job is None:
            return None

    updated = (
        ProcessingJob.objects.filter(pk=job.pk)
        .filter(claimable)
        .update(
            status=ProcessingJob.Status.PROCESSING,
            llm_configured=bool(settings.LLM_CONFIGURED),
            failed_count=0,
            started_at=now,
            finished_at=None,
            error="",
            updated_at=now,
        )
    )
    if not updated:
        return None
    return ProcessingJob.objects.get(pk=job.pk)


def run_classification_job(
    job: ProcessingJob,
    *,
    provider: ClassificationProvider | None = None,
    batch_size: int | None = None,
) -> ProcessingJob:
    """Process all unclassified reviews for a job; update progress counters."""
    provider = provider or get_classification_provider()
    batch_size = batch_size or int(getattr(settings, "CLASSIFY_BATCH_SIZE", 15))
    registry = ThemeRegistry()
    notes: list[str] = []

    if provider.name == "fallback":
        notes.append(
            "Using deterministic FallbackProvider (no LLM API key or provider unavailable). "
            "Theme discovery is cue-based and weaker than an LLM."
        )

    pending = reviews_needing_classification(job)

    # Pre-pass NONE filter (no provider call)
    still_need: list[Review] = []
    none_count = 0
    for review in pending:
        if classify_review_locally_none(review):
            none_count += 1
        else:
            still_need.append(review)

    processed = job.review_count - len(pending) + none_count
    class_count = ReviewClassification.objects.filter(review__job=job).count()

    for batch in _chunks(still_need, batch_size):
        written, batch_errors = classify_batch_with_provider(
            batch, provider, registry
        )
        notes.extend(batch_errors)
        processed += len(batch)
        class_count = ReviewClassification.objects.filter(review__job=job).count()
        job.processed_count = processed
        job.classification_count = class_count
        job.save(update_fields=["processed_count", "classification_count", "updated_at"])

    # Any stragglers still unclassified → fallback NONE/General
    leftovers = reviews_needing_classification(job)
    if leftovers:
        fb = FallbackProvider()
        written, batch_errors = classify_batch_with_provider(
            leftovers, fb, registry, fallback=fb
        )
        notes.extend(batch_errors)
        processed = job.review_count
        class_count = ReviewClassification.objects.filter(review__job=job).count()

    job.processed_count = job.review_count
    job.classification_count = ReviewClassification.objects.filter(review__job=job).count()
    job.status = ProcessingJob.Status.COMPLETED
    job.finished_at = timezone.now()
    if notes:
        job.error = "; ".join(notes)[:2000]
    job.save(
        update_fields=[
            "processed_count",
            "classification_count",
            "status",
            "finished_at",
            "error",
            "updated_at",
        ]
    )
    return job


def process_next_job(*, job_id: int | None = None) -> ProcessingJob | None:
    job = claim_job(job_id=job_id)
    if job is None:
        return None
    try:
        return run_classification_job(job)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Job %s failed", job.pk)
        job.status = ProcessingJob.Status.FAILED
        job.error = "Classification failed. Review worker logs for details."
        job.failed_count = len(reviews_needing_classification(job))
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "error", "failed_count", "finished_at", "updated_at"])
        return job
