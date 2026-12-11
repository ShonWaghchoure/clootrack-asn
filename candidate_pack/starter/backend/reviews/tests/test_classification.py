import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier
from unittest import skipUnless
from unittest.mock import MagicMock, patch

from django.db import close_old_connections, connection, connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from pydantic import ValidationError as PydanticValidationError

from reviews.llm.base import ProviderError, get_classification_provider
from reviews.llm.fallback import FallbackProvider
from reviews.llm.schemas import LabelOut, parse_batch_payload
from reviews.models import (
    ProcessingJob,
    Review,
    ReviewClassification,
    Theme,
)
from reviews.services.classification import (
    classify_batch_with_provider,
    claim_job,
    process_next_job,
    run_classification_job,
)
from reviews.services.none_filter import is_unclassifiable
from reviews.services.persistence import persist_labels
from reviews.services.theme_discovery import ThemeRegistry


def _make_review(job, external_id, text, rating=3):
    return Review.objects.create(
        job=job,
        external_id=external_id,
        review_date=date(2026, 7, 15),
        city="Pune",
        platform="android",
        rating=rating,
        review_text=text,
    )


class NoneFilterTests(TestCase):
    def test_empty_and_filler_are_none(self):
        for text in ["", "   ", ".", "...", "hmm", "👍", "asdfgh", "jhfdjkshf"]:
            self.assertTrue(is_unclassifiable(text), msg=repr(text))

    def test_real_feedback_is_classifiable(self):
        self.assertFalse(is_unclassifiable("Delivery was late and food was cold"))


class SchemaValidationTests(TestCase):
    def test_invalid_sentiment_rejected(self):
        with self.assertRaises(PydanticValidationError):
            parse_batch_payload(
                {
                    "results": [
                        {
                            "review_id": "X1",
                            "labels": [
                                {"theme": "Delivery", "sub_theme": "Time", "sentiment": "angry"}
                            ],
                        }
                    ]
                }
            )

    def test_theme_none_string_rejected(self):
        with self.assertRaises(PydanticValidationError):
            LabelOut(theme="NONE", sub_theme="NONE", sentiment="neutral")

    def test_malformed_payload_rejected(self):
        with self.assertRaises(PydanticValidationError):
            parse_batch_payload({"results": "nope"})

    def test_none_subtheme_is_invalid(self):
        with self.assertRaises(PydanticValidationError):
            LabelOut(
                theme="Delivery",
                sub_theme="NONE",
                sentiment="negative",
            )


class ProviderIsolatedTestCase(TestCase):
    def setUp(self):
        super().setUp()
        self._provider_env = patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "",
                "ANTHROPIC_API_KEY": "",
                "GEMINI_API_KEY": "",
                "GROQ_API_KEY": "",
            },
        )
        self._provider_env.start()
        self.addCleanup(self._provider_env.stop)


class FallbackProviderTests(ProviderIsolatedTestCase):
    @override_settings(LLM_PROVIDER="", LLM_CONFIGURED=False)
    def test_factory_uses_fallback_without_key(self):
        provider = get_classification_provider()
        self.assertEqual(provider.name, "fallback")

    @override_settings(LLM_PROVIDER="anthropic", LLM_CONFIGURED=True)
    def test_factory_does_not_pair_override_with_other_provider_key(self):
        import os

        old_anthropic = os.environ.pop("ANTHROPIC_API_KEY", None)
        old_openai = os.environ.get("OPENAI_API_KEY")
        os.environ["OPENAI_API_KEY"] = "only-openai-key"
        try:
            provider = get_classification_provider()
            self.assertEqual(provider.name, "fallback")
        finally:
            if old_anthropic is None:
                os.environ.pop("ANTHROPIC_API_KEY", None)
            else:
                os.environ["ANTHROPIC_API_KEY"] = old_anthropic
            if old_openai is None:
                os.environ.pop("OPENAI_API_KEY", None)
            else:
                os.environ["OPENAI_API_KEY"] = old_openai

    def test_fallback_discovers_unseen_theme_from_cues(self):
        out = FallbackProvider().classify_batch(
            [
                {
                    "review_id": "N1",
                    "review_text": "The drone docking fee at the rooftop hub was ridiculous",
                    "rating": "1",
                }
            ]
        )
        labels = out.results[0].labels
        self.assertTrue(labels)
        # "fee" cue → Pricing; demonstrates dynamic-ish naming without gold taxonomy file
        themes = {label.theme for label in labels}
        self.assertTrue(themes)

    def test_fallback_associates_sentiment_with_each_theme(self):
        out = FallbackProvider().classify_batch(
            [
                {
                    "review_id": "M1",
                    "review_text": "Food tasted amazing but the rider was rude and late",
                    "rating": "3",
                }
            ]
        )
        labels = {label.theme: label.sentiment for label in out.results[0].labels}
        self.assertEqual(labels["Food Quality"], "positive")
        self.assertEqual(labels["Delivery"], "negative")


class MultiThemeAndSentimentTests(TestCase):
    def test_multiple_themes_and_sentiments_persisted(self):
        job = ProcessingJob.objects.create(review_count=1, status=ProcessingJob.Status.PENDING)
        review = _make_review(
            job,
            "M1",
            "Food tasted amazing but the rider was rude and late",
            rating=3,
        )
        registry = ThemeRegistry()
        labels = [
            LabelOut(theme="Food Quality", sub_theme="Taste", sentiment="positive"),
            LabelOut(theme="Delivery", sub_theme="Partner Behaviour", sentiment="negative"),
            LabelOut(theme="Delivery", sub_theme="Delivery Time", sentiment="neutral"),
        ]
        rows = persist_labels(review, labels, registry)
        self.assertEqual(len(rows), 3)
        sentiments = {r.sentiment for r in rows}
        self.assertEqual(sentiments, {"positive", "negative", "neutral"})
        self.assertEqual(review.classifications.filter(is_none=False).count(), 3)


class JobOrchestrationTests(ProviderIsolatedTestCase):
    def test_job_can_only_be_claimed_once_while_active(self):
        job = ProcessingJob.objects.create(
            review_count=1,
            status=ProcessingJob.Status.PENDING,
        )

        claimed = claim_job(job.pk)

        self.assertEqual(claimed.status, ProcessingJob.Status.PROCESSING)
        self.assertIsNone(claim_job(job.pk))
        self.assertIsNone(claim_job())

    @override_settings(CLASSIFY_STALE_AFTER_SECONDS=60)
    def test_stale_processing_job_can_be_reclaimed(self):
        job = ProcessingJob.objects.create(
            review_count=1,
            status=ProcessingJob.Status.PROCESSING,
        )
        ProcessingJob.objects.filter(pk=job.pk).update(
            updated_at=timezone.now() - timedelta(seconds=61)
        )

        reclaimed = claim_job()

        self.assertEqual(reclaimed.pk, job.pk)
        self.assertEqual(reclaimed.status, ProcessingJob.Status.PROCESSING)
        self.assertGreater(reclaimed.updated_at, job.updated_at)

    def test_failed_job_requires_explicit_retry(self):
        job = ProcessingJob.objects.create(
            review_count=1,
            status=ProcessingJob.Status.FAILED,
        )

        self.assertIsNone(claim_job())
        self.assertEqual(claim_job(job.pk).status, ProcessingJob.Status.PROCESSING)

    def test_none_reviews_via_job(self):
        job = ProcessingJob.objects.create(review_count=2, status=ProcessingJob.Status.PENDING)
        _make_review(job, "N1", "hmm", rating=1)
        _make_review(job, "N2", "👍", rating=5)
        process_next_job(job_id=job.pk)
        job.refresh_from_db()
        self.assertEqual(job.status, ProcessingJob.Status.COMPLETED)
        self.assertEqual(ReviewClassification.objects.filter(is_none=True).count(), 2)
        self.assertFalse(Theme.objects.filter(name__iexact="NONE").exists())

    def test_new_unseen_theme_names_from_mock_provider(self):
        job = ProcessingJob.objects.create(review_count=1, status=ProcessingJob.Status.PENDING)
        _make_review(job, "U1", "The hyperloop locker was jammed shut", rating=1)

        mock = MagicMock()
        mock.name = "mock"
        mock.classify_batch.return_value = parse_batch_payload(
            {
                "results": [
                    {
                        "review_id": "U1",
                        "labels": [
                            {
                                "theme": "Hyperloop Lockers",
                                "sub_theme": "Jammed Door",
                                "sentiment": "negative",
                            }
                        ],
                    }
                ]
            }
        )
        job = ProcessingJob.objects.get(pk=job.pk)
        job.status = ProcessingJob.Status.PROCESSING
        job.save(update_fields=["status"])
        run_classification_job(job, provider=mock)
        self.assertTrue(Theme.objects.filter(name="Hyperloop Lockers").exists())
        self.assertEqual(
            ReviewClassification.objects.filter(theme__name="Hyperloop Lockers").count(),
            1,
        )

    def test_idempotent_rerun_does_not_duplicate(self):
        job = ProcessingJob.objects.create(review_count=1, status=ProcessingJob.Status.PENDING)
        _make_review(job, "I1", "Delivery was late", rating=1)
        process_next_job(job_id=job.pk)
        first = ReviewClassification.objects.count()
        # Reset to pending and run again — already classified reviews skipped
        job.refresh_from_db()
        job.status = ProcessingJob.Status.PENDING
        job.finished_at = None
        job.save(update_fields=["status", "finished_at"])
        process_next_job(job_id=job.pk)
        self.assertEqual(ReviewClassification.objects.count(), first)

    def test_partial_batch_provider_failure_uses_fallback(self):
        job = ProcessingJob.objects.create(review_count=1, status=ProcessingJob.Status.PENDING)
        review = _make_review(job, "P1", "Refund never arrived after cold food", rating=1)
        registry = ThemeRegistry()

        failing = MagicMock()
        failing.name = "flaky"
        failing.classify_batch.side_effect = ProviderError("boom")

        written, errors = classify_batch_with_provider(
            [review], failing, registry, fallback=FallbackProvider()
        )
        self.assertTrue(errors)
        self.assertGreater(written, 0)
        self.assertTrue(review.classifications.exists())

    @override_settings(LLM_CONFIGURED=False)
    def test_process_job_without_api_key_completes(self):
        job = ProcessingJob.objects.create(review_count=1, status=ProcessingJob.Status.PENDING)
        _make_review(job, "F1", "App crashed at checkout", rating=1)
        result = process_next_job(job_id=job.pk)
        self.assertIsNotNone(result)
        result.refresh_from_db()
        self.assertEqual(result.status, ProcessingJob.Status.COMPLETED)
        self.assertIn("FallbackProvider", result.error)
        self.assertTrue(result.reviews.first().classifications.exists())


@skipUnless(connection.vendor == "postgresql", "row-lock concurrency requires PostgreSQL")
class JobClaimConcurrencyTests(TransactionTestCase):
    def test_only_one_worker_claims_a_pending_job(self):
        job = ProcessingJob.objects.create(
            review_count=1,
            status=ProcessingJob.Status.PENDING,
        )
        barrier = Barrier(2)

        def claim():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                claimed = claim_job(job.pk)
                return claimed.pk if claimed else None
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: claim(), range(2)))

        self.assertEqual(results.count(job.pk), 1)
        self.assertEqual(ProcessingJob.objects.get(pk=job.pk).status, ProcessingJob.Status.PROCESSING)
