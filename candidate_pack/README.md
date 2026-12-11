# Zesto Review Insights

Zesto Review Insights is a Django/React product for importing app-store reviews, discovering themes and sentiments, and inspecting trends. It is a working take-home submission: no hardcoded production data, fixed gold taxonomy, or required LLM key.

## Prerequisites

- Docker with Docker Compose (recommended)
- Or Python 3.12, Node.js 20.19+ (Vite 8), and npm for separate local processes

## Docker startup

From `candidate_pack/starter`:

```bash
cp .env.example .env
docker compose up --build
```

Open:

- UI: `http://localhost:3000`
- API: `http://localhost:8000`
- Health: `http://localhost:8000/api/health`

The backend runs migrations and demo-data initialization on startup. The API (Gunicorn), dedicated database-backed worker, PostgreSQL, and static frontend (Nginx) are separate services. API port `${API_PORT:-8000}` and UI port `${WEB_PORT:-3000}` are configurable. PostgreSQL uses a named volume.

On a fresh database, Compose queues the supplied `data/reviews.csv` for classification; the dashboard populates as the worker completes it. Set `SEED_SAMPLE_DATA=0` in `.env` to disable this. `data/labels.csv` is never imported or used for predictions.

Optional LLM keys belong only in `.env`, never `.env.example`, source code, or browser settings. Without a key, the app uses the documented deterministic fallback and remains operational.

## Environment

Copy `.env.example` and leave secrets empty unless intentionally configured.

- Database: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL`
- Django: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_TIME_ZONE`, `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS`, `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `DJANGO_SECURE_HSTS_PRELOAD`, `DJANGO_SESSION_COOKIE_SECURE`, `DJANGO_CSRF_COOKIE_SECURE`, `DJANGO_TRUST_PROXY_SSL`
- Providers: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`
- Provider selection/model: `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`
- Worker: `CLASSIFY_BATCH_SIZE`, `CLASSIFY_POLL_SECONDS`, `CLASSIFY_STALE_AFTER_SECONDS`
- Demo seed: `SEED_SAMPLE_DATA`, `SAMPLE_REVIEWS_CSV`
- Ports/frontend proxy: `API_PORT`, `WEB_PORT`, `VITE_API_BASE_URL`

`VITE_API_BASE_URL` is normally empty. The Compose Nginx server proxies `/api` to `http://backend:8000`; local Vite development proxies it to `http://127.0.0.1:8000`. No browser credential configuration is required.

### Gemini API key

1. Create a key in [Google AI Studio](https://aistudio.google.com/apikey) with your Google account.
2. Put it in `candidate_pack/starter/.env` (copied from `.env.example`):

   ```dotenv
   GEMINI_API_KEY=your-key
   LLM_PROVIDER=gemini
   LLM_MODEL=gemini-4-hydrogen
   ```

3. Recreate the API and worker so they load the new environment:

   ```bash
   cd candidate_pack/starter
   docker compose up -d --force-recreate backend worker
   ```

Do not paste the key into chat, commit it, or put it in a `VITE_*` variable. The provider key stays in the backend/worker environment. Confirm it is detected with `/api/health` (`llm_configured: true`) and inspect `docker compose logs worker`. Google currently documents `gemini-4-hydrogen` as a fast model available on free and paid API tiers; availability and quotas can depend on project/account verification. Check Google's [model guide](https://ai.google.dev/gemini-api/docs/choosing-a-model) and [pricing](https://ai.google.dev/gemini-api/docs/pricing) before a large import. No key is required to start or use the fallback.

## Local development without Docker

Backend:

```bash
cd candidate_pack/starter/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Run the worker in a second terminal:

```bash
cd candidate_pack/starter/backend
source .venv/bin/activate
python manage.py process_jobs --loop
```

The local database defaults to `backend/db.sqlite3` when `DATABASE_URL` is unset.
The supplied demo CSV can be queued once against an empty local database:

```bash
SEED_SAMPLE_DATA=1 python manage.py seed_sample_reviews --path ../../data/reviews.csv
```

The seed command skips if any reviews already exist. It reads only `reviews.csv`; `labels.csv` remains evaluation-only.

Frontend:

```bash
cd candidate_pack/starter/frontend
npm ci
npm run dev -- --host 0.0.0.0 --port 3000
```

Vite proxies `/api` to `http://127.0.0.1:8000` by default in local development.

## Production settings

The example `.env` is development-only (`DJANGO_DEBUG=1`, wildcard host, and a local-only fallback secret). Before a public deployment, set `DJANGO_DEBUG=0`, a long random `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, and HTTPS/proxy settings appropriate to the deployment. Production mode refuses to start with a missing secret or wildcard host. Run `python manage.py check --deploy` after configuring it. The Compose demo serves HTTP; terminate TLS at a trusted reverse proxy.

## API

| Method | Path | Contract |
|---|---|---|
| `GET` | `/api/health` | Process/database/LLM status |
| `POST` | `/api/import` | Multipart CSV in field `file`; returns `202` and a job |
| `GET` | `/api/jobs/{job_id}` | Processing status and counters |
| `GET` | `/api/export/labels.csv` | `202/409` until failed or complete; then `200 text/csv` |
| `GET` | `/api/overview` | Real portfolio metrics |
| `GET` | `/api/themes` | Theme volume/sentiment summary |
| `GET` | `/api/themes/{theme_id}` | Theme/sub-theme drill-down |
| `GET` | `/api/reviews` | Paginated search/filter response |
| `GET` | `/api/trends` | Volume, sentiment, prior-period comparison, and emerging signals |

Import:

```bash
curl -F "file=@candidate_pack/data/reviews.csv" http://localhost:8000/api/import
```

The importer accepts up to 1,000 UTF-8 CSV rows. Required fields are `review_id`, `date`, and `review_text`; city, platform, and rating are adapted. Duplicate IDs and malformed rows are rejected.

Wait for job status `completed`, then export:

```bash
curl -o my_labels.csv http://localhost:8000/api/export/labels.csv
```

Export headers are exactly:

```text
review_id,theme,sub_theme,sentiment
```

NONE reviews export as `NONE,NONE,neutral`.

## Evaluation

With a completed export:

```bash
python3 candidate_pack/check_labels.py my_labels.csv
```

The script loads `candidate_pack/data/labels.csv` only for evaluation. It reports theme precision/recall/F1 and sentiment accuracy by matching themes across review sets.

Verified fallback result on the supplied 300-review dataset:

- Theme precision: `0.76`
- Theme recall: `0.70`
- Theme F1: `0.73`
- Sentiment accuracy: `0.76` on 324 shared `(review, theme)` pairs

These metrics use the local fallback with no API key and are not a claim for live LLM quality.

## Tests

Backend (Python 3.12 environment):

```bash
cd candidate_pack/starter/backend
python manage.py check
python manage.py test reviews.tests -v 1
```

Frontend:

```bash
cd candidate_pack/starter/frontend
npm ci
npm run build
npx playwright install chromium
npm run test:e2e
```

`npm run test:e2e` expects the app running at `http://127.0.0.1:3000` (override with `E2E_BASE_URL`). It covers upload, worker polling, completed export, dashboard/review filters, theme drill-down, trends, invalid-file feedback, and a mobile viewport. `npm audit` checks frontend dependencies.

## Architecture and product

- Normalized Django models: `ProcessingJob`, `Review`, `Theme`, `SubTheme`, `ReviewClassification`
- A dedicated database-backed worker avoids Celery/Redis; stale processing jobs can be reclaimed after `CLASSIFY_STALE_AFTER_SECONDS`
- Themes/sub-themes are discovered at runtime; `labels.csv` is never used for prediction
- A review may receive multiple theme classifications with per-label sentiments
- Trend negative count and negative rate are separate metrics; emerging issues are descriptive signals, not statistical certainty
- Chosen extra feature: trend analysis and emerging-issue signals, helping a product owner spot worsening review themes

## Known limitations

- Docker/PostgreSQL Compose startup and the Playwright browser journey are verified locally, including loading and classifying the supplied 300 review records on PostgreSQL 16.
- Live OpenAI/Anthropic/Gemini/Groq quality has not been evaluated; no real key was used.
- The deterministic fallback is cue-based and can miss novel taxonomy or contextual nuance.
- Frontend browser automation is present; there are no dedicated lint/type-check or component-test scripts.
- The recorded fallback evaluation is not a provider-backed quality claim.
- Authentication and per-customer data isolation are not part of this take-home; do not expose it as a multi-tenant service with private customer data.
- Compose is a local HTTP demo; public deployment still needs TLS termination and environment-specific host/proxy configuration.
- No source data or provider credentials are committed.

## AI tools

GitHub Copilot CLI was used for repository inspection, implementation, tests, documentation, and the submission reliability pass.
