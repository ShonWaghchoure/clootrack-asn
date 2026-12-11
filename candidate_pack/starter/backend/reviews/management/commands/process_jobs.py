"""Poll and run pending ProcessingJob classification work."""

from __future__ import annotations

import logging
import time

from django.conf import settings
from django.core.management.base import BaseCommand

from reviews.services.classification import process_next_job

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Process pending review classification jobs (database-backed worker)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--loop",
            action="store_true",
            help="Poll forever for pending jobs.",
        )
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process at most one job then exit (default if neither flag set).",
        )
        parser.add_argument("--job-id", type=int, default=None, help="Process a specific job id.")
        parser.add_argument(
            "--poll-seconds",
            type=float,
            default=None,
            help="Sleep between polls when --loop is set.",
        )

    def handle(self, *args, **options):
        loop = options["loop"]
        poll = options["poll_seconds"]
        if poll is None:
            poll = float(getattr(settings, "CLASSIFY_POLL_SECONDS", 2))
        job_id = options["job_id"]

        if loop:
            self.stdout.write(self.style.NOTICE(f"Worker looping every {poll}s"))
            while True:
                job = process_next_job(job_id=job_id)
                if job is None:
                    # Only honor job_id once in loop mode
                    job_id = None
                    time.sleep(poll)
                    continue
                self.stdout.write(
                    self.style.SUCCESS(f"Job {job.pk} → {job.status} ({job.classification_count} labels)")
                )
                job_id = None
        else:
            job = process_next_job(job_id=job_id)
            if job is None:
                self.stdout.write("No pending jobs.")
                return
            self.stdout.write(
                self.style.SUCCESS(f"Job {job.pk} → {job.status} ({job.classification_count} labels)")
            )
