import csv
import io
from datetime import date, timedelta

from django.core.exceptions import ValidationError as DjangoValidationError
from django.conf import settings
from django.db import connection, models
from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import ProcessingJob, Review, ReviewClassification, Theme
from .serializers import ProcessingJobSerializer
from .services.import_csv import import_review_csv
from .services.trends import (
    aggregate_periods,
    parse_filter,
    period_totals,
    theme_comparison as theme_comparison_metrics,
)


@api_view(["GET"])
def health(request):
    """Liveness/readiness: confirms process is up and the database answers."""
    database = "ok"
    overall = "ok"
    http_status = status.HTTP_200_OK

    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        # Do not leak connection strings or stack traces to clients.
        database = "unavailable"
        overall = "unavailable"
        http_status = status.HTTP_503_SERVICE_UNAVAILABLE

    return Response(
        {
            "status": overall,
            "database": database,
            "llm_configured": bool(settings.LLM_CONFIGURED),
        },
        status=http_status,
    )


@api_view(["POST"])
def import_reviews(request):
    upload = request.FILES.get("file")
    if upload is None:
        return Response(
            {"error": "file", "detail": "Multipart field 'file' is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        job = import_review_csv(upload)
    except DjangoValidationError as exc:
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        return Response(
            {"error": "invalid_csv", "detail": detail},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(
        {
            "job": ProcessingJobSerializer(job).data,
            "message": "Import accepted; classification is queued.",
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(["GET"])
def job_status(request, job_id):
    try:
        job = ProcessingJob.objects.get(pk=job_id)
    except ProcessingJob.DoesNotExist:
        return Response(
            {"error": "not_found", "detail": "Processing job not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response(ProcessingJobSerializer(job).data)


@api_view(["GET"])
def export_labels(request):
    job = ProcessingJob.objects.order_by("-created_at").first()
    if job is None:
        return Response(
            {"status": "not_started", "message": "No import job exists yet."},
            status=status.HTTP_404_NOT_FOUND,
        )
    if job.status in (ProcessingJob.Status.PENDING, ProcessingJob.Status.PROCESSING):
        return Response(
            {
                "status": job.status,
                "message": "Classification is not complete; export is not available yet.",
                "progress": job.progress_pct,
            },
            status=status.HTTP_202_ACCEPTED,
        )
    if job.status == ProcessingJob.Status.FAILED:
        return Response(
            {
                "status": "failed",
                "message": "Classification failed; no partial export is available.",
                "safe_error": "The classification worker failed.",
            },
            status=status.HTTP_409_CONFLICT,
        )

    classifications = (
        ReviewClassification.objects.filter(review__job=job)
        .select_related("review", "theme", "sub_theme")
        .order_by("review__external_id", "id")
    )
    if not classifications.exists():
        return Response(
            {
                "status": "completed",
                "message": "Processing is complete but no classifications are available.",
            },
            status=status.HTTP_409_CONFLICT,
        )
    classified_review_count = (
        ReviewClassification.objects.filter(review__job=job)
        .values("review_id")
        .distinct()
        .count()
    )
    if classified_review_count != job.review_count:
        return Response(
            {
                "status": "completed",
                "message": "The completed job has missing review classifications; no partial export is available.",
            },
            status=status.HTTP_409_CONFLICT,
        )

    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["review_id", "theme", "sub_theme", "sentiment"])
    for classification in classifications.iterator():
        writer.writerow(
            [
                classification.review.external_id,
                classification.export_theme,
                classification.export_sub_theme,
                classification.sentiment,
            ]
        )
    response = HttpResponse(output.getvalue(), content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="labels.csv"'
    return response


@api_view(["GET"])
def overview(request):
    total_reviews = Review.objects.count()
    total_classifications = ReviewClassification.objects.filter(is_none=False).count()
    sentiment_counts = dict(
        ReviewClassification.objects.filter(is_none=False)
        .values("sentiment")
        .annotate(count=Count("id"))
        .values_list("sentiment", "count")
    )
    latest_job = ProcessingJob.objects.order_by("-created_at").first()
    return Response(
        {
            "total_reviews": total_reviews,
            "classified_reviews": Review.objects.filter(classifications__isnull=False).distinct().count(),
            "classification_count": total_classifications,
            "theme_count": Theme.objects.count(),
            "none_count": ReviewClassification.objects.filter(is_none=True).count(),
            "sentiments": {
                "positive": sentiment_counts.get("positive", 0),
                "negative": sentiment_counts.get("negative", 0),
                "neutral": sentiment_counts.get("neutral", 0),
            },
            "job": ProcessingJobSerializer(latest_job).data if latest_job else None,
        }
    )


@api_view(["GET"])
def theme_list(request):
    themes = (
        Theme.objects.annotate(
            review_count=Count("classifications__review", distinct=True),
            positive_count=Count(
                "classifications",
                filter=Q(classifications__is_none=False, classifications__sentiment="positive"),
            ),
            negative_count=Count(
                "classifications",
                filter=Q(classifications__is_none=False, classifications__sentiment="negative"),
            ),
            neutral_count=Count(
                "classifications",
                filter=Q(classifications__is_none=False, classifications__sentiment="neutral"),
            ),
        )
        .filter(review_count__gt=0)
        .order_by("-review_count", "name")
    )
    return Response(
        [
            {
                "id": theme.pk,
                "name": theme.name,
                "slug": theme.slug,
                "review_count": theme.review_count,
                "sentiments": {
                    "positive": theme.positive_count,
                    "negative": theme.negative_count,
                    "neutral": theme.neutral_count,
                },
            }
            for theme in themes
        ]
    )


@api_view(["GET"])
def theme_detail(request, theme_id):
    try:
        theme = Theme.objects.get(pk=theme_id)
    except (Theme.DoesNotExist, ValueError):
        return Response(
            {"error": "not_found", "detail": "Theme not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    subthemes = (
        theme.sub_themes.annotate(
            review_count=Count("classifications__review", distinct=True),
        )
        .filter(review_count__gt=0)
        .order_by("-review_count", "name")
    )
    review_count = Review.objects.filter(classifications__theme=theme).distinct().count()
    return Response(
        {
            "id": theme.pk,
            "name": theme.name,
            "slug": theme.slug,
            "review_count": review_count,
            "subthemes": [
                {"id": subtheme.pk, "name": subtheme.name, "slug": subtheme.slug,
                 "review_count": subtheme.review_count}
                for subtheme in subthemes
            ],
        }
    )


@api_view(["GET"])
def trends(request):
    granularity = request.query_params.get("granularity", "month").strip().lower()
    if granularity not in {"day", "week", "month"}:
        return Response(
            {"error": "invalid_granularity", "detail": "granularity must be day, week, or month."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    coverage = Review.objects.aggregate(
        earliest=models.Min("review_date"),
        latest=models.Max("review_date"),
    )
    earliest, latest = coverage["earliest"], coverage["latest"]
    if earliest is None or latest is None:
        return Response({
            "range": {"start": None, "end": None, "granularity": granularity},
            "previous_range": {"start": None, "end": None},
            "time_series": [],
            "theme_trends": [],
            "comparison": {
                "negative_review_count_change": 0,
                "negative_sentiment_rate_change_pp": 0.0,
                "current": {"review_count": 0, "negative_count": 0, "negative_rate_pct": 0.0},
                "previous": {"review_count": 0, "negative_count": 0, "negative_rate_pct": 0.0},
            },
            "emerging_issues": [],
            "message": "No imported reviews are available.",
        })

    start_text = request.query_params.get("start", "").strip()
    end_text = request.query_params.get("end", "").strip()
    start = parse_date(start_text) if start_text else None
    end = parse_date(end_text) if end_text else None
    if start_text and start is None:
        return Response(
            {"error": "invalid_start", "detail": "start must be an ISO YYYY-MM-DD date."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if end_text and end is None:
        return Response(
            {"error": "invalid_end", "detail": "end must be an ISO YYYY-MM-DD date."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if start is None:
        start = max(earliest, latest - timedelta(days=29))
    if end is None:
        end = latest
    if start > end:
        return Response(
            {"error": "invalid_date_range", "detail": "start must be on or before end."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    theme_filter = request.query_params.get("theme", "").strip() or None
    subtheme_filter = request.query_params.get("sub_theme", "").strip() or None
    try:
        theme_obj, subtheme_obj = parse_filter(theme_filter, subtheme_filter)
    except ValueError as exc:
        return Response(
            {"error": "invalid_filter", "detail": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    duration = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=duration - 1)

    time_series, theme_trends = aggregate_periods(
        start, end, granularity, theme_obj, subtheme_obj
    )
    current = period_totals(start, end, theme_obj, subtheme_obj)
    previous = period_totals(previous_start, previous_end, theme_obj, subtheme_obj)
    negative_count_change = current["negative_count"] - previous["negative_count"]
    negative_rate_change = round(
        current["negative_rate_pct"] - previous["negative_rate_pct"],
        2,
    )
    theme_comparison, _, _ = theme_comparison_metrics(
        start, end, theme_obj, subtheme_obj
    )

    emerging_issues = []
    for item in theme_comparison:
        current_theme = item["current"]
        previous_theme = item["previous"]
        theme_negative_count_change = item["negative_count_change"]
        theme_negative_rate_change = item["negative_rate_change_pp"]
        rule_signals = (
            current_theme["negative_count"] >= 2
            and (
                theme_negative_count_change >= 1
                and (
                    theme_negative_rate_change >= 10.0
                    or (
                        previous_theme["negative_count"] == 0
                        and current_theme["negative_count"] >= 2
                    )
                )
            )
        )
        if rule_signals:
            emerging_issues.append({
                "theme": item["theme"],
                "signal": "potential emerging issue",
                "negative_count_change": theme_negative_count_change,
                "negative_rate_change_pp": theme_negative_rate_change,
                "current_negative_count": current_theme["negative_count"],
                "previous_negative_count": previous_theme["negative_count"],
                "rule": "At least 2 negative reviews in the current period, a negative-count increase of at least 1, and either a negative-rate increase of at least 10 percentage points or a move from 0 to at least 2 negative reviews.",
                "caution": "This is a descriptive signal from available reviews, not a statistically validated certainty.",
            })

    return Response({
        "range": {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "granularity": granularity,
        },
        "previous_range": {
            "start": previous_start.isoformat(),
            "end": previous_end.isoformat(),
        },
        "time_series": time_series,
        "theme_trends": theme_trends,
        "comparison": {
            "negative_review_count_change": negative_count_change,
            "negative_sentiment_rate_change_pp": negative_rate_change,
            "current": current,
            "previous": previous,
        },
        "emerging_issues": emerging_issues,
    })


class ReviewPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ReviewListView(ListAPIView):
    pagination_class = ReviewPagination

    def get_queryset(self):
        queryset = (
            Review.objects.all()
            .select_related("job")
            .prefetch_related(
                "classifications__theme",
                "classifications__sub_theme",
            )
            .distinct()
        )
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(review_text__icontains=search)
                | Q(external_id__icontains=search)
                | Q(city__icontains=search)
            )

        theme = self.request.query_params.get("theme", "").strip()
        if theme:
            try:
                theme_filter = Q(classifications__theme_id=int(theme))
            except ValueError:
                theme_filter = (
                    Q(classifications__theme__slug__iexact=theme)
                    | Q(classifications__theme__name__iexact=theme)
                )
            queryset = queryset.filter(theme_filter)

        sub_theme = self.request.query_params.get("sub_theme", "").strip()
        if sub_theme:
            try:
                sub_filter = Q(classifications__sub_theme_id=int(sub_theme))
            except ValueError:
                sub_filter = (
                    Q(classifications__sub_theme__slug__iexact=sub_theme)
                    | Q(classifications__sub_theme__name__iexact=sub_theme)
                )
            queryset = queryset.filter(sub_filter)

        sentiment = self.request.query_params.get("sentiment", "").strip().lower()
        if sentiment:
            if sentiment not in {"positive", "negative", "neutral"}:
                raise DjangoValidationError("sentiment must be positive, negative, or neutral.")
            queryset = queryset.filter(classifications__sentiment=sentiment)

        date_from = self.request.query_params.get("date_from", "").strip()
        date_to = self.request.query_params.get("date_to", "").strip()
        if date_from:
            parsed = parse_date(date_from)
            if parsed is None:
                raise DjangoValidationError("date_from must be an ISO YYYY-MM-DD date.")
            queryset = queryset.filter(review_date__gte=parsed)
        if date_to:
            parsed = parse_date(date_to)
            if parsed is None:
                raise DjangoValidationError("date_to must be an ISO YYYY-MM-DD date.")
            queryset = queryset.filter(review_date__lte=parsed)

        city = self.request.query_params.get("city", "").strip()
        if city:
            queryset = queryset.filter(city__iexact=city)
        platform = self.request.query_params.get("platform", "").strip()
        if platform:
            queryset = queryset.filter(platform__iexact=platform)
        rating = self.request.query_params.get("rating", "").strip()
        if rating:
            try:
                rating_value = int(rating)
            except ValueError:
                raise DjangoValidationError("rating must be an integer from 1 to 5.")
            if rating_value not in range(1, 6):
                raise DjangoValidationError("rating must be an integer from 1 to 5.")
            queryset = queryset.filter(rating=rating_value)
        return queryset.order_by("-review_date", "external_id")

    def list(self, request, *args, **kwargs):
        try:
            return super().list(request, *args, **kwargs)
        except DjangoValidationError as exc:
            return Response(
                {"error": "invalid_filters", "detail": exc.messages},
                status=status.HTTP_400_BAD_REQUEST,
            )

    def get_serializer_context(self):
        return {"request": self.request}

    def get_serializer_class(self):
        from rest_framework import serializers

        class ReviewSerializer(serializers.ModelSerializer):
            review_id = serializers.CharField(source="external_id", read_only=True)
            classifications = serializers.SerializerMethodField()

            class Meta:
                model = Review
                fields = [
                    "id",
                    "review_id",
                    "review_date",
                    "city",
                    "platform",
                    "rating",
                    "review_text",
                    "classifications",
                ]

            def get_classifications(self, obj):
                return [
                    {
                        "id": item.pk,
                        "theme": item.theme.name if item.theme else "NONE",
                        "sub_theme": item.sub_theme.name if item.sub_theme else "NONE",
                        "sentiment": item.sentiment,
                        "is_none": item.is_none,
                    }
                    for item in obj.classifications.all()
                ]

        return ReviewSerializer
