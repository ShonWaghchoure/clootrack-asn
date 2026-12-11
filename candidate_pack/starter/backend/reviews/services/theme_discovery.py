"""Upsert and normalize dynamically discovered themes / sub-themes."""

from __future__ import annotations

import re
from dataclasses import dataclass

from django.db import transaction
from django.utils.text import slugify

from reviews.models import SubTheme, Theme


def normalize_label_name(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", (name or "").strip())
    cleaned = cleaned.strip(" -_|/")
    if not cleaned:
        return ""
    # Preserve common acronyms and avoid oddly titled API/UX terms.
    preserved = {"app", "ui", "ux", "gps", "api", "otp", "cod", "upi", "atm"}
    words = cleaned.split()
    normalized_words = [
        word.upper() if word.lower() in preserved
        else word[:1].upper() + word[1:].lower()
        for word in words
    ]
    return " ".join(normalized_words)


def make_slug(name: str) -> str:
    base = slugify(name)[:160] or "topic"
    return base


@dataclass
class ResolvedTheme:
    theme: Theme
    sub_theme: SubTheme | None


class ThemeRegistry:
    """In-job cache so equivalent labels collapse to one Theme/SubTheme."""

    def __init__(self) -> None:
        self._themes_by_slug: dict[str, Theme] = {
            t.slug: t for t in Theme.objects.all()
        }
        self._sub_by_key: dict[tuple[int, str], SubTheme] = {
            (s.theme_id, s.slug): s for s in SubTheme.objects.select_related("theme")
        }
        # Map alternate slugs → canonical slug seen earlier in this job
        self._slug_aliases: dict[str, str] = {}

    def _canonical_theme_slug(self, slug: str) -> str:
        slug = self._slug_aliases.get(slug, slug)
        if slug in self._themes_by_slug:
            return slug
        for existing in list(self._themes_by_slug):
            if existing.replace("-", "") == slug.replace("-", ""):
                self._slug_aliases[slug] = existing
                return existing
            # Merge common generic suffix variants, e.g. "Delivery" / "Delivery Experience".
            existing_parts = existing.split("-")
            slug_parts = slug.split("-")
            shorter = min(existing_parts, slug_parts, key=len)
            longer = max(existing_parts, slug_parts, key=len)
            if len(shorter) == 1 and longer[:1] == shorter:
                self._slug_aliases[slug] = existing
                return existing
        return slug

    @transaction.atomic
    def resolve(self, theme_name: str, sub_theme_name: str | None) -> ResolvedTheme:
        theme_name = normalize_label_name(theme_name)
        if not theme_name:
            raise ValueError("empty theme name")
        raw_slug = make_slug(theme_name)
        slug = self._canonical_theme_slug(raw_slug)

        theme = self._themes_by_slug.get(slug)
        if theme is None:
            theme, _ = Theme.objects.get_or_create(
                slug=slug,
                defaults={"name": theme_name},
            )
            self._themes_by_slug[slug] = theme
        self._slug_aliases[raw_slug] = theme.slug

        sub: SubTheme | None = None
        sub_name = normalize_label_name(sub_theme_name or "")
        if sub_name:
            sub_slug = make_slug(sub_name)
            key = (theme.id, sub_slug)
            sub = self._sub_by_key.get(key)
            if sub is None:
                sub, _ = SubTheme.objects.get_or_create(
                    theme=theme,
                    slug=sub_slug,
                    defaults={"name": sub_name},
                )
                self._sub_by_key[key] = sub
        return ResolvedTheme(theme=theme, sub_theme=sub)
