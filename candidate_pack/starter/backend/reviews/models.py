from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils.text import slugify


class ProcessingJob(models.Model):
    """Tracks one CSV import and its asynchronous classification run."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    review_count = models.PositiveIntegerField(default=0)
    processed_count = models.PositiveIntegerField(default=0)
    classification_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    error = models.TextField(blank=True, default="")
    llm_configured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"ProcessingJob<{self.pk} {self.status}>"

    @property
    def progress_pct(self) -> int:
        if self.review_count <= 0:
            return 0 if self.status != self.Status.COMPLETED else 100
        return min(100, int(100 * self.processed_count / self.review_count))


class Review(models.Model):
    """A single imported customer review (CSV row)."""

    job = models.ForeignKey(
        ProcessingJob,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    external_id = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="CSV review_id",
    )
    review_date = models.DateField(db_index=True)
    city = models.CharField(max_length=64, db_index=True)
    platform = models.CharField(max_length=32, db_index=True)
    rating = models.PositiveSmallIntegerField()
    review_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["external_id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name="review_rating_between_1_and_5",
            ),
        ]
        indexes = [
            models.Index(fields=["review_date", "city"]),
            models.Index(fields=["platform", "rating"]),
            models.Index(fields=["job", "external_id"]),
        ]

    def __str__(self) -> str:
        return self.external_id


class Theme(models.Model):
    """Dynamically discovered theme. Not seeded from labels.csv."""

    name = models.CharField(max_length=128)
    slug = models.SlugField(max_length=160, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="uniq_theme_name_ci",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:160] or "theme"
        super().save(*args, **kwargs)


class SubTheme(models.Model):
    """Child topic under a discovered theme."""

    theme = models.ForeignKey(
        Theme,
        on_delete=models.CASCADE,
        related_name="sub_themes",
    )
    name = models.CharField(max_length=128)
    slug = models.SlugField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["theme_id", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["theme", "slug"],
                name="uniq_subtheme_slug_per_theme",
            ),
            models.UniqueConstraint(
                fields=["theme", "name"],
                name="uniq_subtheme_name_per_theme",
            ),
        ]
        indexes = [
            models.Index(fields=["theme", "slug"]),
        ]

    def __str__(self) -> str:
        return f"{self.theme.name} / {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:160] or "sub-theme"
        super().save(*args, **kwargs)


class ReviewClassification(models.Model):
    """One theme (and optional sub-theme) label for a review, with sentiment.

    Meaningless / unclassifiable reviews use is_none=True with null theme and
    sub_theme. Export maps those rows to theme=NONE, sub_theme=NONE — without
    inserting a Theme named NONE into the taxonomy tables.
    """

    class Sentiment(models.TextChoices):
        POSITIVE = "positive", "Positive"
        NEGATIVE = "negative", "Negative"
        NEUTRAL = "neutral", "Neutral"

    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name="classifications",
    )
    theme = models.ForeignKey(
        Theme,
        on_delete=models.PROTECT,
        related_name="classifications",
        null=True,
        blank=True,
    )
    sub_theme = models.ForeignKey(
        SubTheme,
        on_delete=models.PROTECT,
        related_name="classifications",
        null=True,
        blank=True,
    )
    sentiment = models.CharField(max_length=16, choices=Sentiment.choices)
    is_none = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True for unclassifiable reviews (exported as NONE).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["review_id", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(sentiment__in=["positive", "negative", "neutral"]),
                name="classification_sentiment_allowed",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        is_none=True,
                        theme__isnull=True,
                        sub_theme__isnull=True,
                        sentiment="neutral",
                    )
                    | Q(is_none=False, theme__isnull=False)
                ),
                name="classification_none_xor_theme",
            ),
            models.UniqueConstraint(
                fields=["review"],
                condition=Q(is_none=True),
                name="uniq_none_classification_per_review",
            ),
            models.UniqueConstraint(
                fields=["review", "theme", "sub_theme"],
                condition=Q(is_none=False) & Q(sub_theme__isnull=False),
                name="uniq_review_theme_subtheme",
            ),
            models.UniqueConstraint(
                fields=["review", "theme"],
                condition=Q(is_none=False) & Q(sub_theme__isnull=True),
                name="uniq_review_theme_without_subtheme",
            ),
        ]
        indexes = [
            models.Index(fields=["sentiment"]),
            models.Index(fields=["theme", "sentiment"]),
            models.Index(fields=["is_none", "sentiment"]),
        ]

    def __str__(self) -> str:
        if self.is_none:
            return f"{self.review_id}:NONE"
        return f"{self.review_id}:{self.theme_id}/{self.sub_theme_id}:{self.sentiment}"

    def clean(self):
        super().clean()
        if self.is_none:
            if self.theme_id is not None or self.sub_theme_id is not None:
                raise ValidationError("NONE classifications must not reference a theme.")
            if self.sentiment != self.Sentiment.NEUTRAL:
                raise ValidationError("NONE classifications must use neutral sentiment.")
            return
        if self.theme_id is None:
            raise ValidationError("Classified rows require a theme.")
        if self.sub_theme_id is not None and self.sub_theme.theme_id != self.theme_id:
            raise ValidationError("Sub-theme must belong to the selected theme.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def export_theme(self) -> str:
        return "NONE" if self.is_none else self.theme.name

    @property
    def export_sub_theme(self) -> str:
        if self.is_none:
            return "NONE"
        if self.sub_theme_id is None:
            return ""
        return self.sub_theme.name
