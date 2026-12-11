from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from reviews.models import (
    ProcessingJob,
    Review,
    ReviewClassification,
    SubTheme,
    Theme,
)


class ProcessingJobTests(TestCase):
    def test_progress_pct_derived_from_counts(self):
        job = ProcessingJob.objects.create(review_count=4, processed_count=1)
        self.assertEqual(job.progress_pct, 25)

    def test_progress_pct_zero_reviews(self):
        job = ProcessingJob.objects.create(review_count=0, processed_count=0)
        self.assertEqual(job.progress_pct, 0)


class ReviewModelTests(TestCase):
    def setUp(self):
        self.job = ProcessingJob.objects.create()

    def _review(self, **kwargs):
        defaults = {
            "job": self.job,
            "external_id": "VAL-00001",
            "review_date": date(2026, 7, 1),
            "city": "Pune",
            "platform": "android",
            "rating": 3,
            "review_text": "Good food",
        }
        defaults.update(kwargs)
        return Review.objects.create(**defaults)

    def test_external_id_unique(self):
        self._review()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self._review(external_id="VAL-00001")

    def test_rating_out_of_range_rejected(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self._review(external_id="VAL-00002", rating=6)


class ClassificationModelTests(TestCase):
    def setUp(self):
        self.job = ProcessingJob.objects.create()
        self.review = Review.objects.create(
            job=self.job,
            external_id="VAL-00010",
            review_date=date(2026, 8, 1),
            city="Delhi",
            platform="ios",
            rating=2,
            review_text="Late delivery and cold food",
        )
        self.theme = Theme.objects.create(name="Delivery", slug="delivery")
        self.sub = SubTheme.objects.create(
            theme=self.theme,
            name="Delivery Time",
            slug="delivery-time",
        )

    def test_multiple_classifications_per_review(self):
        food = Theme.objects.create(name="Food Quality", slug="food-quality")
        taste = SubTheme.objects.create(theme=food, name="Taste", slug="taste")
        ReviewClassification.objects.create(
            review=self.review,
            theme=self.theme,
            sub_theme=self.sub,
            sentiment=ReviewClassification.Sentiment.NEGATIVE,
        )
        ReviewClassification.objects.create(
            review=self.review,
            theme=food,
            sub_theme=taste,
            sentiment=ReviewClassification.Sentiment.NEGATIVE,
        )
        self.assertEqual(self.review.classifications.count(), 2)

    def test_none_classification_without_theme_row(self):
        row = ReviewClassification.objects.create(
            review=self.review,
            is_none=True,
            sentiment=ReviewClassification.Sentiment.NEUTRAL,
        )
        self.assertTrue(row.is_none)
        self.assertIsNone(row.theme_id)
        self.assertEqual(row.export_theme, "NONE")
        self.assertEqual(row.export_sub_theme, "NONE")
        self.assertFalse(Theme.objects.filter(name="NONE").exists())

    def test_only_one_none_per_review(self):
        ReviewClassification.objects.create(
            review=self.review,
            is_none=True,
            sentiment=ReviewClassification.Sentiment.NEUTRAL,
        )
        # full_clean() surfaces unique constraints as ValidationError before insert.
        with self.assertRaises(ValidationError):
            ReviewClassification.objects.create(
                review=self.review,
                is_none=True,
                sentiment=ReviewClassification.Sentiment.NEUTRAL,
            )

    def test_none_with_theme_rejected(self):
        with self.assertRaises(ValidationError):
            ReviewClassification.objects.create(
                review=self.review,
                is_none=True,
                theme=self.theme,
                sentiment=ReviewClassification.Sentiment.NEUTRAL,
            )

    def test_subtheme_must_belong_to_theme(self):
        other = Theme.objects.create(name="Packaging", slug="packaging")
        with self.assertRaises(ValidationError):
            ReviewClassification.objects.create(
                review=self.review,
                theme=other,
                sub_theme=self.sub,
                sentiment=ReviewClassification.Sentiment.NEGATIVE,
            )

    def test_duplicate_theme_subtheme_rejected(self):
        ReviewClassification.objects.create(
            review=self.review,
            theme=self.theme,
            sub_theme=self.sub,
            sentiment=ReviewClassification.Sentiment.NEGATIVE,
        )
        with self.assertRaises(ValidationError):
            ReviewClassification.objects.create(
                review=self.review,
                theme=self.theme,
                sub_theme=self.sub,
                sentiment=ReviewClassification.Sentiment.POSITIVE,
            )

    def test_theme_slug_unique(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Theme.objects.create(name="Delivery Dup", slug="delivery")
