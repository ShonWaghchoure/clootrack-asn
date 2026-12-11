"""Deterministic local classifier used when no LLM API key is configured.

Limitations (intentional honesty):
- Uses a small cue lexicon of food-delivery vernacular, NOT the gold labels.csv taxonomy.
- Will miss novel topics that an LLM would invent.
- Theme names come from matched cues, not free-form discovery.
- Prefer configuring a real LLM key for evaluation-quality results.
"""

from __future__ import annotations

import re

from .schemas import BatchClassificationOut, LabelOut, ReviewLabelsOut, parse_batch_payload

# Cue → (theme, sub_theme). Domain vernacular for fallback only — not gold labels.
_CUES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"\b(deliver(?:y|ed)|eta|rider|driver|late|delayed)\b", re.I), "Delivery", "Delivery Experience"),
    (re.compile(r"\b(track(?:ing|er)?|arriving soon)\b", re.I), "Delivery", "Order Tracking"),
    (re.compile(r"\b(taste|tasted|tasty|tasteless|delicious|bland|burnt|spicy|flavour|flavor)\b", re.I), "Food Quality", "Taste"),
    (re.compile(r"\b(cold|stale|fresh|warm|temperature|rubbery)\b", re.I), "Food Quality", "Temperature & Freshness"),
    (re.compile(r"\b(portion|half empty|barely any|quantity|too little food)\b", re.I), "Food Quality", "Portion Size"),
    (re.compile(r"\b(packag(?:e|ing)|box|spillage|leak|spilt|spilled|crushed|squashed)\b", re.I), "Packaging", "Packaging Quality"),
    (re.compile(r"\b(missing|never in the bag|wrong (item|order)|incorrect)\b", re.I), "Order Accuracy", "Missing Or Wrong Items"),
    (re.compile(r"\b(refund|support|customer care|chatbot|complaint|agent)\b", re.I), "Customer Support", "Support Experience"),
    (re.compile(r"\b(fee|fees|charge|charges|expensive|price|pricing|coupon|discount|wallet)\b", re.I), "Pricing & Offers", "Fees And Value"),
    (re.compile(r"\b(app|crash|bug|search|payment|checkout|login|update)\b", re.I), "App Experience", "App Usability"),
]


def _match_scope(text: str, match: re.Match[str]) -> str:
    """Return the clause closest to a matched cue instead of the whole review."""
    boundaries = [0]
    boundaries.extend(
        separator.end()
        for separator in re.finditer(
            r"[.!?;]|\b(?:but|however|although|yet)\b",
            text,
            flags=re.I,
        )
    )
    boundaries.append(len(text))
    for start, end in zip(boundaries, boundaries[1:]):
        if start <= match.start() < end:
            return text[start:end]
    start = max(0, match.start() - 70)
    end = min(len(text), match.end() + 70)
    return text[start:end]


def _sentiment_for(text: str, rating: int | None = None) -> str:
    lower = text.lower()
    neg = sum(
        1
        for w in (
            "bad",
            "worst",
            "terrible",
            "late",
            "cold",
            "refund",
            "uninstall",
            "fed up",
            "annoying",
            "unacceptable",
            "missing",
            "never",
            "slow",
            "rude",
        )
        if w in lower
    )
    pos = sum(
        1
        for w in (
            "good",
            "great",
            "love",
            "loved",
            "superb",
            "brilliant",
            "excellent",
            "amazing",
            "happy",
            "quick",
            "fast",
            "perfect",
        )
        if w in lower
    )
    if neg > pos:
        return "negative"
    if pos > neg:
        return "positive"
    if rating is not None:
        if rating <= 2:
            return "negative"
        if rating >= 4:
            return "positive"
    return "neutral"


def classify_text(review_id: str, text: str, rating: int | None = None) -> ReviewLabelsOut:
    labels: list[LabelOut] = []
    seen: set[tuple[str, str]] = set()
    review_text = text or ""
    for pattern, theme, sub_theme in _CUES:
        match = pattern.search(review_text)
        if match:
            local_scope = _match_scope(review_text, match)
            key = (theme.lower(), sub_theme.lower())
            if key in seen:
                continue
            seen.add(key)
            labels.append(
                LabelOut(
                    theme=theme,
                    sub_theme=sub_theme,
                    sentiment=_sentiment_for(local_scope, rating),  # type: ignore[arg-type]
                )
            )
    # Cap to avoid labeling every incidental cue explosion
    labels = labels[:3]
    if not labels and (text or "").strip():
        labels.append(
            LabelOut(
                theme="General Feedback",
                sub_theme="Unspecified",
                sentiment=_sentiment_for(text, rating),  # type: ignore[arg-type]
            )
        )
    return ReviewLabelsOut(review_id=review_id, labels=labels)


class FallbackProvider:
    """Local deterministic classifier — operational without an API key."""

    name = "fallback"

    def classify_batch(self, reviews: list[dict[str, str]]) -> BatchClassificationOut:
        results = [
            classify_text(
                row["review_id"],
                row.get("review_text") or "",
                rating=int(row["rating"]) if row.get("rating") not in (None, "") else None,
            )
            for row in reviews
        ]
        return parse_batch_payload({"results": [r.model_dump() for r in results]})
