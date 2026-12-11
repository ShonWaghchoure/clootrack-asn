"""Sentiment token normalization."""

from __future__ import annotations

from reviews.models import ReviewClassification

ALLOWED = {
    ReviewClassification.Sentiment.POSITIVE,
    ReviewClassification.Sentiment.NEGATIVE,
    ReviewClassification.Sentiment.NEUTRAL,
}


def normalize_sentiment(value: object) -> str:
    if value is None:
        raise ValueError("sentiment is required")
    text = str(value).strip().lower()
    aliases = {
        "pos": "positive",
        "neg": "negative",
        "+": "positive",
        "-": "negative",
    }
    text = aliases.get(text, text)
    if text not in ALLOWED:
        raise ValueError(f"invalid sentiment: {value!r}")
    return text
