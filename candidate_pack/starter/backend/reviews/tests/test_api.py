from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APITestCase

from reviews.models import (
    ProcessingJob,
    Review,
    ReviewClassification,
    SubTheme,
    Theme,
)
from reviews.services.classification import process_next_job


def csv_upload(content: str, name: str = "reviews.csv") -> SimpleUploadedFile:
    return SimpleUploadedFile(name, content.encode("utf-8"), content_type="text/csv")


class TrendsApiTests(APITestCase):
    def setUp(self):
        self.job = ProcessingJob.objects.create(
            status=ProcessingJob.Status.COMPLETED,
            review_count=6,
            processed_count=6,
        )
        self.delivery = Theme.objects.create(name="Delivery", slug="delivery")
        self.delivery_time = SubTheme.objects.create(
            theme=self.delivery,
            name="Delivery Time",
            slug="delivery-time",
        )
        self.food = Theme.objects.create(name="Food Quality", slug="food-quality")
        self.taste = SubTheme.objects.create(
            theme=self.food,
            name="Taste",
            slug="taste",
        )
        rows = [
            ("T-1", date(2026, 1, 1), 1, "Delivery late", self.delivery, self.delivery_time, "negative"),
            ("T-2", date(2026, 1, 2), 1, "Late again", self.delivery, self.delivery_time, "negative"),
            ("T-3", date(2026, 1, 10), 5, "Food amazing", self.food, self.taste, "positive"),
            ("T-4", date(2026, 2, 1), 1, "Delivery late", self.delivery, self.delivery_time, "negative"),
            ("T-5", date(2026, 2, 2), 1, "Rider rude", self.delivery, self.delivery_time, "negative"),
            ("T-6", date(2026, 2, 10), 4, "Great taste", self.food, self.taste, "positive"),
        ]
        for external_id, review_date, rating, text, theme, subtheme, sentiment in rows:
            review = Review.objects.create(
                job=self.job,
                external_id=external_id,
                review_date=review_date,
                city="Pune",
                platform="android",
                rating=rating,
                review_text=text,
            )
            ReviewClassification.objects.create(
                review=review,
                theme=theme,
                sub_theme=subtheme,
                sentiment=sentiment,
            )

    def test_empty_dataset_contract(self):
        ReviewClassification.objects.all().delete()
        Review.objects.all().delete()
        ProcessingJob.objects.all().delete()
        response = self.client.get("/api/trends")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["time_series"], [])
        self.assertEqual(body["emerging_issues"], [])
        self.assertIn("No imported reviews", body["message"])

    def test_default_range_uses_actual_coverage(self):
        response = self.client.get("/api/trends")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["range"]["end"], "2026-02-10")
        self.assertEqual(body["range"]["start"], "2026-01-12")

    def test_date_boundaries_and_month_aggregation(self):
        response = self.client.get(
            "/api/trends",
            {"start": "2026-01-01", "end": "2026-02-28", "granularity": "month"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        points = body["time_series"]
        self.assertEqual([p["period"] for p in points], ["2026-01-01", "2026-02-01"])
        self.assertEqual(points[0]["volume"], 3)
        self.assertEqual(points[1]["volume"], 3)
        self.assertEqual(points[0]["negative"], 2)
        self.assertEqual(points[1]["negative"], 2)

    def test_equal_duration_previous_period(self):
        response = self.client.get(
            "/api/trends",
            {"start": "2026-02-01", "end": "2026-02-10", "granularity": "day"},
        )
        body = response.json()
        self.assertEqual(body["previous_range"], {
            "start": "2026-01-22",
            "end": "2026-01-31",
        })
        self.assertEqual(body["comparison"]["current"]["negative_count"], 2)
        self.assertEqual(body["comparison"]["previous"]["negative_count"], 0)
        self.assertEqual(body["comparison"]["negative_review_count_change"], 2)
        self.assertGreater(body["comparison"]["negative_sentiment_rate_change_pp"], 0)

    def test_theme_and_subtheme_filters(self):
        response = self.client.get(
            "/api/trends",
            {
                "start": "2026-01-01",
                "end": "2026-02-28",
                "granularity": "month",
                "theme": "delivery",
                "sub_theme": "delivery-time",
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(all(p["volume"] == 2 for p in body["time_series"]))
        self.assertEqual(body["time_series"][0]["negative"], 2)
        self.assertEqual(body["time_series"][1]["negative"], 2)

    def test_sparse_periods_are_filled_with_zeroes(self):
        response = self.client.get(
            "/api/trends",
            {"start": "2026-01-01", "end": "2026-01-31", "granularity": "week"},
        )
        body = response.json()
        self.assertGreaterEqual(len(body["time_series"]), 4)
        volumes = [point["volume"] for point in body["time_series"]]
        self.assertIn(0, volumes)

    def test_invalid_ranges_and_filters(self):
        invalid_range = self.client.get(
            "/api/trends",
            {"start": "2026-03-01", "end": "2026-02-01"},
        )
        self.assertEqual(invalid_range.status_code, 400)
        invalid_granularity = self.client.get("/api/trends", {"granularity": "year"})
        self.assertEqual(invalid_granularity.status_code, 400)
        invalid_theme = self.client.get("/api/trends", {"theme": "Missing Topic"})
        self.assertEqual(invalid_theme.status_code, 400)

    def test_emerging_issue_uses_explainable_rule(self):
        response = self.client.get(
            "/api/trends",
            {"start": "2026-02-01", "end": "2026-02-10", "granularity": "day"},
        )
        body = response.json()
        delivery_issue = next(
            (item for item in body["emerging_issues"] if item["theme"] == "Delivery"),
            None,
        )
        self.assertIsNotNone(delivery_issue)
        self.assertIn("percentage points", delivery_issue["rule"])
        self.assertIn("not a statistically validated certainty", delivery_issue["caution"])

class ImportApiTests(APITestCase):
    def test_valid_import_returns_a_queued_job(self):
        response = self.client.post(
            "/api/import",
            {"file": csv_upload(
                "review_id,date,city,platform,rating,review_text\n"
                "TST-1,2026-08-01,Pune,android,1,The rider was late\n"
            )},
            format="multipart",
        )
        self.assertEqual(response.status_code, 202)
        body = response.json()
        self.assertIn("job", body)
        job_id = body["job"]["id"]
        self.assertEqual(body["job"]["status"], "pending")
        self.assertEqual(body["job"]["review_count"], 1)
        self.assertTrue(ProcessingJob.objects.filter(pk=job_id).exists())
        self.assertIn("queued", body["message"])

    def test_import_requires_file_field(self):
        response = self.client.post("/api/import", {}, format="multipart")
        self.assertEqual(response.status_code, 400)


        self.assertIn("file", str(response.json()))

    def test_import_rejects_missing_columns(self):
        response = self.client.post(
            "/api/import",
            {"file": csv_upload("review_id,text\nTST-1,late")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("detail", response.json())

    def test_import_rejects_duplicate_ids_in_file(self):
        response = self.client.post(
            "/api/import",
            {"file": csv_upload(
                "review_id,date,rating,review_text\n"
                "DUP,2026-08-01,3,Good\n"
                "DUP,2026-08-02,3,Bad\n"
            )},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("duplicate", str(response.json()).lower())

    def test_import_rejects_duplicate_database_id(self):
        job = ProcessingJob.objects.create(review_count=1)
        Review.objects.create(
            job=job,
            external_id="EXISTS",
            review_date=date(2026, 8, 1),
            city="Pune",
            platform="android",
            rating=3,
            review_text="Good",
        )
        response = self.client.post(
            "/api/import",
            {"file": csv_upload(
                "review_id,date,rating,review_text\n"
                "EXISTS,2026-08-01,3,Good\n"
            )},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("duplicate_ids", response.json()["detail"])

    def test_import_rejects_malformed_date_and_rating(self):
        bad_date = self.client.post(
            "/api/import",
            {"file": csv_upload(
                "review_id,date,rating,review_text\n"
                "BAD-1,not-a-date,3,Good\n"
            )},
            format="multipart",
        )
        self.assertEqual(bad_date.status_code, 400)
        bad_rating = self.client.post(
            "/api/import",
            {"file": csv_upload(
                "review_id,date,rating,review_text\n"
                "BAD-2,2026-08-01,none,Good\n"
            )},
            format="multipart",
        )
        self.assertEqual(bad_rating.status_code, 400)

    def test_import_rejects_wrong_extension(self):
        response = self.client.post(
            "/api/import",
            {"file": SimpleUploadedFile("reviews.txt", b"x", content_type="text/plain")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_import_rejects_more_than_1000_rows(self):
        lines = ["review_id,date,rating,review_text"]
        lines.extend(f"TST-{i},2026-08-01,3,Good" for i in range(1001))
        response = self.client.post(
            "/api/import",
            {"file": csv_upload("\n".join(lines))},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("1,000", str(response.json()))

    def test_import_accepts_utf8_quoted_commas_and_newlines(self):
        response = self.client.post(
            "/api/import",
            {"file": csv_upload(
                'review_id,date,city,platform,rating,review_text\n'
                'UTF-1,2026-08-01,Pune,android,5,"Great food, especially the curry.\n'
                'Would reorder — café review"\n'
            )},
            format="multipart",
        )
        self.assertEqual(response.status_code, 202)
        review = Review.objects.get(external_id="UTF-1")
        self.assertIn("curry", review.review_text)
        self.assertIn("café", review.review_text)

    def test_import_rejects_invalid_utf8(self):
        upload = SimpleUploadedFile(
            "reviews.csv",
            b"review_id,date,rating,review_text\nBAD,2026-08-01,3,\xff",
            content_type="text/csv",
        )
        response = self.client.post(
            "/api/import",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("UTF-8", str(response.json()))

    def test_import_accepts_exactly_1000_rows(self):
        lines = ["review_id,date,rating,review_text"]
        lines.extend(
            f"MAX-{i},2026-08-01,3,\"Quoted review {i}, with a comma\""
            for i in range(1000)
        )
        response = self.client.post(
            "/api/import",
            {"file": csv_upload("\n".join(lines))},
            format="multipart",
        )
        self.assertEqual(response.status_code, 202)
        body = response.json()
        self.assertEqual(body["job"]["review_count"], 1000)

    def test_import_rejects_malformed_quoting(self):
        response = self.client.post(
            "/api/import",
            {"file": csv_upload(
                'review_id,date,rating,review_text\n'
                'BAD,2026-08-01,3,"unterminated\n'
            )},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Malformed CSV", str(response.json()))


class JobAndExportApiTests(APITestCase):
    def test_job_status_contract(self):
        job = ProcessingJob.objects.create(
            review_count=10,
            processed_count=4,
            failed_count=1,
            classification_count=6,
            status=ProcessingJob.Status.PROCESSING,
        )
        response = self.client.get(f"/api/jobs/{job.pk}")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "processing")
        self.assertEqual(body["review_count"], 10)
        self.assertEqual(body["processed_count"], 4)
        self.assertEqual(body["failed_count"], 1)
        self.assertEqual(body["progress"], 40)

    def test_pending_export_returns_202(self):
        ProcessingJob.objects.create(status=ProcessingJob.Status.PENDING, review_count=2)
        response = self.client.get("/api/export/labels.csv")
        self.assertEqual(response.status_code, 202)
        self.assertIn("not complete", response.json()["message"])

    def test_failed_export_returns_409_without_partial_csv(self):
        ProcessingJob.objects.create(
            status=ProcessingJob.Status.FAILED,
            review_count=2,
            failed_count=2,
            error="secret=never expose",
        )
        response = self.client.get("/api/export/labels.csv")
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("never expose", str(response.json()))

    def test_completed_export_headers_none_and_download(self):
        job = ProcessingJob.objects.create(
            status=ProcessingJob.Status.COMPLETED,
            review_count=2,
        )
        review = Review.objects.create(
            job=job,
            external_id="EXP-1",
            review_date=date(2026, 8, 1),
            city="Pune",
            platform="android",
            rating=3,
            review_text="hmm",
        )
        ReviewClassification.objects.create(
            review=review,
            is_none=True,
            sentiment=ReviewClassification.Sentiment.NEUTRAL,
        )
        second = Review.objects.create(
            job=job,
            external_id="EXP-2",
            review_date=date(2026, 8, 2),
            city="Delhi",
            platform="ios",
            rating=5,
            review_text="Excellent",
        )
        theme = Theme.objects.create(name="Food Quality", slug="food-quality")
        subtheme = SubTheme.objects.create(
            theme=theme,
            name="Taste",
            slug="taste",
        )
        ReviewClassification.objects.create(
            review=second,
            theme=theme,
            sub_theme=subtheme,
            sentiment=ReviewClassification.Sentiment.POSITIVE,
        )
        job.classification_count = 2
        job.processed_count = 2
        job.save(update_fields=["classification_count", "processed_count"])

        response = self.client.get("/api/export/labels.csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("labels.csv", response["Content-Disposition"])
        lines = response.content.decode("utf-8").splitlines()
        self.assertEqual(lines[0], "review_id,theme,sub_theme,sentiment")
        self.assertIn("EXP-1,NONE,NONE,neutral", lines)
        self.assertIn("EXP-2,Food Quality,Taste,positive", lines)

    def test_processing_behavior_completes_job_with_fallback(self):
        job = ProcessingJob.objects.create(review_count=1)
        Review.objects.create(
            job=job,
            external_id="PROC-1",
            review_date=date(2026, 8, 1),
            city="Pune",
            platform="android",
            rating=1,
            review_text="Delivery was late",
        )
        completed = process_next_job(job_id=job.pk)
        self.assertEqual(completed.status, ProcessingJob.Status.COMPLETED)
        completed.refresh_from_db()
        self.assertEqual(completed.processed_count, 1)
        self.assertTrue(completed.classification_count > 0)


class DashboardApiTests(APITestCase):
    def setUp(self):
        self.job = ProcessingJob.objects.create(
            status=ProcessingJob.Status.COMPLETED,
            review_count=2,
            processed_count=2,
        )
        self.review1 = Review.objects.create(
            job=self.job,
            external_id="DASH-1",
            review_date=date(2026, 8, 1),
            city="Pune",
            platform="android",
            rating=5,
            review_text="Amazing food",
        )
        self.review2 = Review.objects.create(
            job=self.job,
            external_id="DASH-2",
            review_date=date(2026, 8, 2),
            city="Delhi",
            platform="ios",
            rating=1,
            review_text="Delivery was late",
        )
        self.theme = Theme.objects.create(name="Food Quality", slug="food-quality")
        self.subtheme = SubTheme.objects.create(
            theme=self.theme,
            name="Taste",
            slug="taste",
        )
        ReviewClassification.objects.create(
            review=self.review1,
            theme=self.theme,
            sub_theme=self.subtheme,
            sentiment=ReviewClassification.Sentiment.POSITIVE,
        )
        ReviewClassification.objects.create(
            review=self.review2,
            theme=self.theme,
            sub_theme=self.subtheme,
            sentiment=ReviewClassification.Sentiment.NEGATIVE,
        )

    def test_overview_contract(self):
        response = self.client.get("/api/overview")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total_reviews"], 2)
        self.assertEqual(body["theme_count"], 1)
        self.assertEqual(body["sentiments"]["positive"], 1)
        self.assertEqual(body["sentiments"]["negative"], 1)

    def test_theme_list_and_detail(self):
        list_response = self.client.get("/api/themes")
        self.assertEqual(list_response.status_code, 200)
        body = list_response.json()
        self.assertEqual(body[0]["name"], "Food Quality")
        self.assertEqual(body[0]["review_count"], 2)
        detail = self.client.get(f"/api/themes/{self.theme.pk}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["subthemes"][0]["name"], "Taste")

    def test_review_pagination_search_and_filters(self):
        response = self.client.get("/api/reviews", {
            "page": 1,
            "page_size": 1,
            "search": "amazing",
            "theme": "food-quality",
            "sub_theme": "taste",
            "sentiment": "positive",
            "date_from": "2026-08-01",
            "date_to": "2026-08-01",
        })
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["count"], 1)
        self.assertEqual(len(body["results"]), 1)
        self.assertEqual(body["results"][0]["review_id"], "DASH-1")
        self.assertEqual(body["results"][0]["classifications"][0]["theme"], "Food Quality")

    def test_review_filter_rejects_invalid_values(self):
        sentiment = self.client.get("/api/reviews", {"sentiment": "angry"})
        self.assertEqual(sentiment.status_code, 400)
        date_response = self.client.get("/api/reviews", {"date_from": "not-a-date"})
        self.assertEqual(date_response.status_code, 400)


class SeedSampleReviewsCommandTests(APITestCase):
    @override_settings(SEED_SAMPLE_DATA=True)
    def test_seed_command_imports_only_reviews_and_is_idempotent(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "reviews.csv"
            path.write_text(
                "review_id,date,rating,review_text\n"
                "SAMPLE-1,2026-08-01,5,Great meal\n"
                "SAMPLE-2,2026-08-02,1,Delivery was late\n",
                encoding="utf-8",
            )

            call_command("seed_sample_reviews", path=str(path), verbosity=0)
            call_command("seed_sample_reviews", path=str(path), verbosity=0)

        self.assertEqual(Review.objects.filter(external_id__startswith="SAMPLE-").count(), 2)
        self.assertEqual(ProcessingJob.objects.filter(review_count=2).count(), 1)
