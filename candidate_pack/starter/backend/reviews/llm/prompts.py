"""LLM prompts for open-ended theme discovery (no gold taxonomy)."""

from __future__ import annotations

SYSTEM_PROMPT = """You classify food-delivery app-store reviews into themes and sub-themes.

Rules:
- Invent concise theme and sub-theme names from the review text itself.
- Do NOT assume a fixed taxonomy. New topics are expected.
- A review may have multiple distinct issues → multiple labels.
- Each label has its own sentiment: positive, negative, or neutral (about that theme).
- Ignore incidental words; only label clear customer issues or praise.
- If the text is empty, gibberish, emoji-only, or otherwise meaningless, return an empty labels array for that review.
- Respond with JSON only, matching the schema exactly.
"""


def build_user_prompt(reviews: list[dict[str, str]]) -> str:
    lines = [
        "Classify each review. Return JSON:",
        '{"results":[{"review_id":"...","labels":[{"theme":"...","sub_theme":"...","sentiment":"positive|negative|neutral"}]}]}',
        "",
        "Reviews:",
    ]
    for row in reviews:
        text = (row.get("review_text") or "").replace("\n", " ").strip()
        lines.append(f'- id={row["review_id"]}: "{text}"')
    return "\n".join(lines)
