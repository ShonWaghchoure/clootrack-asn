from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from django.db.models import Q

from reviews.models import Review, ReviewClassification, SubTheme, Theme


def parse_filter(theme: str | None, sub_theme: str | None):
    theme_obj = None
    subtheme_obj = None
    if theme:
        if theme.isdigit():
            theme_obj = Theme.objects.filter(pk=int(theme)).first()
        if theme_obj is None:
            theme_obj = (
                Theme.objects.filter(slug__iexact=theme).first()
                or Theme.objects.filter(name__iexact=theme).first()
            )
        if theme_obj is None:
            raise ValueError("Unknown theme filter.")

    if sub_theme:
        qs = SubTheme.objects.all()
        if theme_obj is not None:
            qs = qs.filter(theme=theme_obj)
        if sub_theme.isdigit():
            subtheme_obj = qs.filter(pk=int(sub_theme)).first()
        if subtheme_obj is None:
            subtheme_obj = (
                qs.filter(slug__iexact=sub_theme).first()
                or qs.filter(name__iexact=sub_theme).first()
            )
        if subtheme_obj is None:
            raise ValueError("Unknown sub-theme filter.")
    return theme_obj, subtheme_obj


def period_key(review_date: date, granularity: str) -> date:
    if granularity == "month":
        return review_date.replace(day=1)
    if granularity == "week":
        return review_date - timedelta(days=review_date.weekday())
    return review_date


def period_dates(start: date, end: date, granularity: str):
    current = period_key(start, granularity)
    end_key = period_key(end, granularity)
    while current <= end_key:
        yield current
        if granularity == "month":
            current = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
        elif granularity == "week":
            current += timedelta(days=7)
        else:
            current += timedelta(days=1)


def review_queryset(start: date, end: date, theme_obj=None, subtheme_obj=None):
    qs = Review.objects.filter(review_date__gte=start, review_date__lte=end)
    if theme_obj is not None:
        qs = qs.filter(classifications__theme=theme_obj)
    if subtheme_obj is not None:
        qs = qs.filter(classifications__sub_theme=subtheme_obj)
    return qs.distinct()


def classifications_queryset(start: date, end: date, theme_obj=None, subtheme_obj=None):
    qs = ReviewClassification.objects.filter(
        is_none=False,
        review__review_date__gte=start,
        review__review_date__lte=end,
    )
    if theme_obj is not None:
        qs = qs.filter(theme=theme_obj)
    if subtheme_obj is not None:
        qs = qs.filter(sub_theme=subtheme_obj)
    return qs.select_related("review", "theme", "sub_theme")


def aggregate_periods(start: date, end: date, granularity: str, theme_obj=None, subtheme_obj=None):
    reviews = review_queryset(start, end, theme_obj, subtheme_obj)
    volume_by_period = defaultdict(int)
    for row in reviews.values_list("review_date", flat=True):
        volume_by_period[period_key(row, granularity)] += 1

    sentiments = {"positive": defaultdict(int), "negative": defaultdict(int), "neutral": defaultdict(int)}
    classifications = classifications_queryset(start, end, theme_obj, subtheme_obj)
    seen_sentiment = set()
    for classification in classifications:
        key = (classification.review_id, classification.sentiment)
        if key in seen_sentiment:
            continue
        seen_sentiment.add(key)
        bucket = period_key(classification.review.review_date, granularity)
        sentiments[classification.sentiment][bucket] += 1

    theme_rows = classifications_queryset(start, end, None, subtheme_obj)
    theme_volume = defaultdict(set)
    theme_negative = defaultdict(set)
    theme_volume_total = {}
    theme_negative_total = {}
    for classification in theme_rows:
        if classification.theme_id is None:
            continue
        theme_name = classification.theme.name
        theme_volume[(theme_name, period_key(classification.review.review_date, granularity))].add(
            classification.review_id
        )
        if classification.sentiment == "negative":
            theme_negative[(theme_name, period_key(classification.review.review_date, granularity))].add(
                classification.review_id
            )

    theme_names = sorted({name for name, _ in theme_volume})
    theme_series = []
    for theme_name in theme_names:
        points = []
        for bucket in period_dates(start, end, granularity):
            volume = len(theme_volume[(theme_name, bucket)])
            negative = len(theme_negative[(theme_name, bucket)])
            points.append({
                "period": bucket.isoformat(),
                "volume": volume,
                "negative": negative,
                "negative_rate_pct": round(100 * negative / volume, 2) if volume else 0.0,
            })
            theme_volume_total[theme_name] = theme_volume_total.get(theme_name, 0) + volume
            theme_negative_total[theme_name] = theme_negative_total.get(theme_name, 0) + negative
        theme_series.append({
            "theme": theme_name,
            "series": points,
            "review_count": theme_volume_total.get(theme_name, 0),
            "negative_count": theme_negative_total.get(theme_name, 0),
        })

    overall = []
    for bucket in period_dates(start, end, granularity):
        overall.append({
            "period": bucket.isoformat(),
            "volume": volume_by_period[bucket],
            "positive": sentiments["positive"][bucket],
            "negative": sentiments["negative"][bucket],
            "neutral": sentiments["neutral"][bucket],
        })

    return overall, theme_series


def period_totals(start: date, end: date, theme_obj=None, subtheme_obj=None):
    volume = review_queryset(start, end, theme_obj, subtheme_obj).count()
    negative_ids = set(
        classifications_queryset(start, end, theme_obj, subtheme_obj)
        .filter(sentiment="negative")
        .values_list("review_id", flat=True)
    )
    return {
        "review_count": volume,
        "negative_count": len(negative_ids),
        "negative_rate_pct": round(100 * len(negative_ids) / volume, 2) if volume else 0.0,
    }


def theme_comparison(start: date, end: date, theme_obj=None, subtheme_obj=None):
    names_qs = (
        ReviewClassification.objects.filter(
            is_none=False,
            review__review_date__gte=start,
            review__review_date__lte=end,
        )
        .exclude(theme=None)
        .select_related("theme")
    )
    if theme_obj is not None:
        names_qs = names_qs.filter(theme=theme_obj)
    if subtheme_obj is not None:
        names_qs = names_qs.filter(sub_theme=subtheme_obj)
    theme_names = sorted(set(names_qs.values_list("theme__name", flat=True)))

    duration = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=duration - 1)

    comparison = []
    for theme_name in theme_names:
        theme = Theme.objects.filter(name=theme_name).first()
        if theme is None:
            continue
        current = period_totals(start, end, theme, subtheme_obj)
        previous = period_totals(previous_start, previous_end, theme, subtheme_obj)
        negative_count_change = current["negative_count"] - previous["negative_count"]
        negative_rate_change = round(
            current["negative_rate_pct"] - previous["negative_rate_pct"],
            2,
        )
        comparison.append({
            "theme": theme_name,
            "current": current,
            "previous": previous,
            "negative_count_change": negative_count_change,
            "negative_rate_change_pp": negative_rate_change,
        })
    return comparison, previous_start, previous_end
