"""Load the supplied reviews as demo data when the database is empty."""

from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError

from reviews.models import Review
from reviews.services.import_csv import import_review_csv


class Command(BaseCommand):
    help = "Import the supplied reviews.csv for a fresh demo database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            default=settings.SAMPLE_REVIEWS_CSV,
            help="Path to reviews.csv (defaults to SAMPLE_REVIEWS_CSV).",
        )

    def handle(self, *args, **options):
        if not settings.SEED_SAMPLE_DATA:
            self.stdout.write("Sample-data seeding is disabled.")
            return
        if Review.objects.exists():
            self.stdout.write("Reviews already exist; sample data was not imported.")
            return

        path = Path(options["path"]) if options["path"] else None
        if path is None or not path.is_file():
            raise CommandError(
                "Sample reviews file not found. Set SAMPLE_REVIEWS_CSV or pass --path."
            )

        upload = SimpleUploadedFile(
            path.name,
            path.read_bytes(),
            content_type="text/csv",
        )
        job = import_review_csv(upload)
        self.stdout.write(
            self.style.SUCCESS(
                f"Queued {job.review_count} sample reviews in processing job {job.pk}."
            )
        )
