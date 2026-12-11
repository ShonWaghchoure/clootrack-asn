from __future__ import annotations

import csv
import io
from datetime import date, datetime

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction

from reviews.models import ProcessingJob, Review
from reviews.serializers import ReviewImportRowSerializer

MAX_IMPORT_BYTES = 5 * 1024 * 1024
MAX_IMPORT_ROWS = 1000


def _first_name(names: dict[str, str], candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        if candidate in names:
            return names[candidate]
    return None


def _parse_date(value: str) -> date:
    value = (value or "").strip()
    if not value:
        raise ValueError("review date is required")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        pass
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
        return parsed.date()
    except ValueError as exc:
        raise ValueError("invalid review date") from exc


@transaction.atomic
def import_review_csv(upload) -> ProcessingJob:
    if not getattr(upload, "name", ""):
        raise DjangoValidationError("A CSV file is required.")
    name = upload.name.lower()
    content_type = (getattr(upload, "content_type", "") or "").lower()
    if not name.endswith(".csv") and content_type not in {"text/csv", "application/csv", "application/vnd.ms-excel"}:
        raise DjangoValidationError("File must be a CSV.")
    if getattr(upload, "size", 0) <= 0:
        raise DjangoValidationError("Uploaded CSV is empty.")
    if upload.size > MAX_IMPORT_BYTES:
        raise DjangoValidationError("CSV exceeds the 5 MB size limit.")

    try:
        raw = upload.read(MAX_IMPORT_BYTES + 1)
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DjangoValidationError("CSV must be UTF-8 encoded.") from exc

    if len(raw) > MAX_IMPORT_BYTES:
        raise DjangoValidationError("CSV exceeds the 5 MB size limit.")

    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    if reader.fieldnames is None:
        raise DjangoValidationError("CSV header row is required.")

    headers = {header.strip().lower(): header for header in reader.fieldnames if header}
    id_header = _first_name(headers, ("review_id", "id", "external_id"))
    date_header = _first_name(headers, ("date", "review_date", "timestamp", "created_at"))
    text_header = _first_name(headers, ("review_text", "text", "review", "content"))
    missing = []
    if id_header is None:
        missing.append("review_id")
    if text_header is None:
        missing.append("review_text")
    if date_header is None:
        missing.append("date")
    if missing:
        raise DjangoValidationError(
            "Missing required CSV columns: " + ", ".join(missing)
        )

    rows: list[dict] = []
    seen_ids: set[str] = set()
    try:
        for line_number, source in enumerate(reader, start=2):
            if None in source:
                raise DjangoValidationError(
                    {"rows": [f"Row {line_number}: too many CSV columns."]}
                )
            raw_id = (source.get(id_header) or "").strip()
            raw_text = source.get(text_header) or ""
            if not raw_id:
                raise DjangoValidationError(
                    {"rows": [f"Row {line_number}: review_id is required."]}
                )
            if raw_id in seen_ids:
                raise DjangoValidationError(
                    {"rows": [f"Row {line_number}: duplicate review_id '{raw_id}'."]}
                )
            seen_ids.add(raw_id)
            try:
                parsed_date = _parse_date(source.get(date_header) or "")
            except ValueError as exc:
                raise DjangoValidationError(
                    {"rows": [f"Row {line_number}: {exc}."]}
                )

            city_header = _first_name(headers, ("city",))
            platform_header = _first_name(headers, ("platform",))
            rating_header = _first_name(headers, ("rating",))
            rating_value = source.get(rating_header) if rating_header else None
            if rating_value in (None, ""):
                rating_value = 3
            try:
                rating = int(str(rating_value).strip())
            except (TypeError, ValueError) as exc:
                raise DjangoValidationError(
                    {"rows": [f"Row {line_number}: rating must be an integer from 1 to 5."]}
                ) from exc

            data = {
                "external_id": raw_id,
                "review_date": parsed_date,
                "city": (source.get(city_header) or "").strip() if city_header else "",
                "platform": (source.get(platform_header) or "").strip() if platform_header else "",
                "rating": rating,
                "review_text": raw_text,
            }
            serializer = ReviewImportRowSerializer(data=data)
            if not serializer.is_valid():
                raise DjangoValidationError({"rows": [f"Row {line_number}: {serializer.errors}"]})
            rows.append(serializer.validated_data)
            if len(rows) > MAX_IMPORT_ROWS:
                raise DjangoValidationError("CSV exceeds the 1,000 review limit.")
    except csv.Error as exc:
        raise DjangoValidationError(f"Malformed CSV: {exc}") from exc

    if not rows:
        raise DjangoValidationError("CSV contains no review rows.")

    existing_ids = set(
        Review.objects.filter(external_id__in=[row["external_id"] for row in rows])
        .values_list("external_id", flat=True)
    )
    if existing_ids:
        raise DjangoValidationError(
            {"duplicate_ids": sorted(existing_ids)}
        )

    job = ProcessingJob.objects.create(
        status=ProcessingJob.Status.PENDING,
        review_count=len(rows),
    )
    Review.objects.bulk_create(
        [
            Review(
                job=job,
                external_id=row["external_id"],
                review_date=row["review_date"],
                city=row["city"] or "Unknown",
                platform=row["platform"] or "Unknown",
                rating=row["rating"],
                review_text=row["review_text"],
            )
            for row in rows
        ]
    )
    return job
