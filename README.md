# Zesto Review Insights

A review analytics dashboard for importing customer feedback, discovering themes, and tracking sentiment over time. The application uses a React frontend, a Django REST API, PostgreSQL, and a database-backed worker. It can classify reviews with a configured LLM provider or run without one using a deterministic local fallback.

## Contents

- [Features](#features)
- [Technology](#technology)
- [Run with Docker Compose](#run-with-docker-compose)
- [Configure Gemini](#configure-gemini)
- [Import and analyze reviews](#import-and-analyze-reviews)
- [API reference](#api-reference)
- [Data and evaluation](#data-and-evaluation)
- [Development and tests](#development-and-tests)
- [Configuration](#configuration)
- [Known limitations](#known-limitations)
- [AI assistance](#ai-assistance)

## Features

- CSV import with validation, background job tracking, and progress reporting.
- Multiple theme and sub-theme classifications per review, with positive, negative, or neutral sentiment attached to each classification.
- Runtime theme discovery; the prediction workflow does not use the evaluation labels.
- Meaningless or unclassifiable reviews are represented as `NONE`, without creating a fake theme.
- Overview metrics, theme summaries and drill-down, searchable/filtered paginated reviews, and CSV export.
- Review-volume and sentiment trends with a same-duration previous-period comparison and explainable emerging-issue signals.
- Responsive dashboard with loading, empty, error, and retry states.

## Technology

| Area | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, React Router |
| Charts and server state | Recharts, TanStack Query |
| Backend | Python 3.12, Django 5.1, Django REST Framework |
| Database | PostgreSQL 16 in Compose; SQLite can be used for local backend development |
| Runtime | Docker Compose, Gunicorn, Nginx, a dedicated Django worker |
| Classification | Provider abstraction for Gemini, OpenAI, Anthropic, and Groq; deterministic local fallback |

The worker claims jobs from PostgreSQL; Celery and Redis are not required. The browser calls the API through Nginx at `/api`, so provider and database credentials stay server-side.

## Run with Docker Compose

Prerequisites: Docker Engine/Desktop with the Docker Compose plugin.

From the repository root:

```bash
cd candidate_pack/starter

# Create .env only on first setup. Do not overwrite an existing .env.
if [ ! -f .env ]; then cp .env.example .env; fi

docker compose up --build -d
docker compose ps
```

Compose starts PostgreSQL 16, the Django API, the classification worker, and the Nginx frontend. The backend applies migrations and, on a fresh database, queues `candidate_pack/data/reviews.csv` if `SEED_SAMPLE_DATA=1`.

Open:

- Dashboard: <http://localhost:3000>
- API: <http://localhost:8000>
- Health: <http://localhost:8000/api/health>

The API and UI ports can be changed with `API_PORT` and `WEB_PORT` in `.env`. PostgreSQL data is kept in a named volume when you run `docker compose down`; deleting that volume with `docker compose down -v` permanently removes the local database.

To watch the worker:

```bash
docker compose logs -f worker
```

## Configure Gemini

1. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey).
2. Add it to the ignored local file `candidate_pack/starter/.env`:

   ```dotenv
   GEMINI_API_KEY=your-key
   LLM_PROVIDER=gemini
   LLM_MODEL=gemini-4-hydrogen
   ```

3. Recreate the API and worker to load the settings:

   ```bash
   cd candidate_pack/starter
   docker compose up -d --force-recreate backend worker
   ```

The app must never require an LLM key to start. Without a configured key it uses a deterministic, cue-based fallback. If a provider request fails, the affected batch can fall back locally so an import can still finish. The fallback is less capable at discovering nuanced or unfamiliar topics than an LLM.

`GET /api/health` reports whether a provider key is configured; it does not validate that the key authenticates successfully. Verify a new key with a small import and inspect the resulting job. Provider usage can consume quota or incur charges; review Google's [model guidance](https://ai.google.dev/gemini-api/docs/choosing-a-model) and [pricing](https://ai.google.dev/gemini-api/docs/pricing). Imported review text is sent to the configured provider for classification, so do not submit sensitive content unless your data-handling terms allow it.

Never put a provider key in this README, `.env.example`, source code, a `VITE_*` setting, or a public commit. The repository ignores `.env`; keep the real key in the local server/worker environment only.

## Import and analyze reviews

### CSV format

Upload a UTF-8 CSV with no more than **1,000 review rows** and **5 MB**. The multipart field must be named `file`.

Required columns are accepted under these names:

| Required value | Accepted headers |
|---|---|
| Review ID | `review_id`, `id`, `external_id` |
| Review date | `date`, `review_date`, `timestamp`, `created_at` |
| Review text | `review_text`, `text`, `review`, `content` |

`city`, `platform`, and `rating` are optional; missing rating defaults to 3. Dates must be parseable ISO dates or timestamps. Quoted commas and newlines in review text are supported. Empty files, malformed rows, invalid ratings, duplicate IDs in a file, and IDs already in the database are rejected with a validation message.

### Upload flow

1. In the dashboard, open **Import** and choose a CSV.
2. The API validates it, creates a job, and returns without waiting for classification.
3. The worker processes the job in batches. The Import page polls status and shows progress/failures.
4. After completion, dashboard queries refresh and the latest job's labels can be exported.

Example from the repository root:

```bash
curl -F "file=@candidate_pack/data/sample2.csv" \
  http://localhost:8000/api/import
```

The five small upload fixtures are `candidate_pack/data/sample1.csv` through `sample5.csv`. Each has five varied reviews and unique IDs. Each file can be imported only once into a given database; use another fixture or new review IDs for another import. The seeded 300-review example is already loaded on a fresh Compose database.

Failed jobs can be explicitly retried by ID:

```bash
cd candidate_pack/starter
docker compose exec -T worker \
  python manage.py process_jobs --job-id JOB_ID --once
```

## API reference

All routes are prefixed with `/api`.

| Method and path | Description |
|---|---|
| `GET /health` | Application/database health and whether an LLM key is configured. |
| `POST /import` | Multipart CSV (`file`); returns `202 Accepted` and a queued job. |
| `GET /jobs/{job_id}` | Job status, totals, progress, timestamps, and safe error text. |
| `GET /export/labels.csv` | Export for the latest job; only returns CSV after complete processing. |
| `GET /overview` | Portfolio totals and classification-record sentiment counts. |
| `GET /themes` | Themes with review counts and sentiment summaries. |
| `GET /themes/{theme_id}` | Theme/sub-theme drill-down. |
| `GET /reviews` | Paginated review search and filters. |
| `GET /trends` | Volume, sentiment, theme trends, and period comparison. |

### Job and export behavior

Import responds with a job object, including its `id` and initial `status`:

```json
{
  "job": {
    "id": 42,
    "status": "pending",
    "review_count": 5,
    "processed_count": 0,
    "failed_count": 0,
    "progress": 0
  },
  "message": "Import accepted; classification is queued."
}
```

Poll `GET /api/jobs/42`; status is `pending`, `processing`, `completed`, or `failed`. Export returns a non-success status while the latest job is pending/running or failed; it never disguises partial results as a completed file. A successful export is `text/csv`, named `labels.csv`, with exactly this header order:

```text
review_id,theme,sub_theme,sentiment
```

An unclassifiable review is exported as `NONE,NONE,neutral`.

### Reviews and trends query parameters

`GET /api/reviews` supports `search`, `theme`, `sub_theme`, `sentiment`, `date_from`, `date_to`, `city`, `platform`, `rating`, `page`, and `page_size` (default 20, maximum 100). Sentiment must be `positive`, `negative`, or `neutral`; dates use `YYYY-MM-DD`.

`GET /api/trends` supports:

- `start`, `end`: ISO dates; when omitted, the range is derived from imported review dates.
- `granularity`: `day`, `week`, or `month`.
- `theme`, `sub_theme`: optional ID, name, or slug filters.

The comparison window immediately precedes the selected range and has the same number of days. Negative review-count change is a count difference; negative sentiment-rate change is expressed in percentage points. An emerging issue is a descriptive signal when the current theme has at least two negative reviews, negative volume has increased, and its negative rate rose by at least 10 percentage points or the negative count moved from zero to at least two. This rule is not a statistical certainty.

Example:

```bash
curl "http://localhost:8000/api/trends?start=2026-12-01&end=2026-12-11&granularity=day"
```

## Data and evaluation

- `candidate_pack/data/reviews.csv` contains the supplied demo reviews. Compose imports it only when the database has no reviews and demo seeding is enabled.
- `candidate_pack/data/labels.csv` is ground truth for evaluation only. It is **never** read by the runtime classifier.
- `candidate_pack/data/sample1.csv` through `sample5.csv` are small import fixtures.

After a completed export, run the supplied evaluator from the repository root:

```bash
curl --fail -o my_labels.csv http://localhost:8000/api/export/labels.csv
python3 candidate_pack/check_labels.py my_labels.csv
```

The documented baseline used the deterministic fallback on the supplied 300-review dataset: theme precision **0.76**, recall **0.70**, F1 **0.73**, and sentiment accuracy **0.76** on 324 shared `(review, theme)` pairs. These are fallback evaluation results, not a claim about Gemini quality. A configured key does not retroactively reclassify reviews already processed; new imports use the configured provider.

## Development and tests

### Backend checks in Compose

```bash
cd candidate_pack/starter
docker compose exec -T backend python manage.py check

# Prevent tests from using any developer-configured provider credentials.
docker compose exec -T \
  -e LLM_PROVIDER= \
  -e OPENAI_API_KEY= \
  -e ANTHROPIC_API_KEY= \
  -e GEMINI_API_KEY= \
  -e GROQ_API_KEY= \
  backend python manage.py test reviews.tests -v 1
```

### Frontend build and focused test

```bash
cd candidate_pack/starter/frontend
npm ci
node --test src/lib/api-errors.test.js
npm run build
```

### Browser journey

With the app running, install Chromium once and run:

```bash
cd candidate_pack/starter/frontend
npx playwright install chromium
npm run test:e2e
```

The browser journey imports test reviews, polls a job, verifies export, explores filters and trends, and checks a mobile layout. Use a disposable development database: tests add reviews/jobs. If an LLM key is configured, the test import may call that provider and use quota.

Last recorded checks: Django system check passed; **67 backend tests** passed with provider credentials disabled; **2 focused frontend tests** passed; the Vite production build passed; the Docker/PostgreSQL stack was healthy. A five-review Gemini import completed with 5/5 processed, 0 failed, and 8 classification records. The full seeded dataset remains fallback-classified; live Gemini quality has not been evaluated against all 300 ground-truth labels.

## Configuration

See `candidate_pack/starter/.env.example` for variable names and safe defaults. Important settings:

| Purpose | Variables |
|---|---|
| Database | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL` |
| Django | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_TIME_ZONE`, security/cookie settings |
| Provider | `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, provider-specific `*_API_KEY` |
| Worker | `CLASSIFY_BATCH_SIZE`, `CLASSIFY_POLL_SECONDS`, `CLASSIFY_STALE_AFTER_SECONDS` |
| Demo seed | `SEED_SAMPLE_DATA`, `SAMPLE_REVIEWS_CSV` |
| Ports | `API_PORT`, `WEB_PORT`, `VITE_API_BASE_URL` |

The checked-in defaults are for local development, not public production deployment. A public deployment needs an explicit Django secret, explicit allowed hosts, HTTPS/TLS termination, secure proxy settings, authentication, and access controls.

## Known limitations

- The deterministic fallback is heuristic and can miss novel themes, sarcasm, or context.
- Only a small five-review Gemini job has been live-verified here; provider quality and evaluation metrics on the full labelled dataset remain unverified.
- Dashboard sentiment cards count classification records, not unique reviews. A review with multiple labels may contribute to multiple sentiment counts, so the counts can sum to more than total reviews.
- Authentication and per-customer data isolation are not implemented. Do not expose this demo as a multi-tenant service for private customer data.
- Compose is configured as a local HTTP demo; production requires environment-specific deployment and TLS.

## AI assistance

GitHub Copilot CLI was used as a coding assistant during development. The implementation and reported checks are documented in this README.
