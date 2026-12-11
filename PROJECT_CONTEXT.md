# PROJECT_CONTEXT — Review Insights (Zesto)

> Living brief for the take-home. Updated as work progresses. Phase sections preserve their historical state; the current checkpoint above supersedes older status and next-task notes below.

| Checkpoint | Status | Date |
|---|---|---|
| Prompt 1 — Repository inspection | **COMPLETE** | 2026-12-11 |
| Prompt 2 — Architecture finalization | **COMPLETE** | 2026-12-11 |
| Prompt 3 — Backend foundation (models, settings, health, migrations, tests) | **COMPLETE** (verified with SQLite: migrations, checks, model/health tests; Docker/Postgres not runnable here) | 2026-12-11 |
| Prompt 4 — Review classification engine | **COMPLETE** (verified with Python 3.12 and SQLite; Docker/Postgres not runnable here) | 2026-12-11 |
| Prompt 5 — API workflow (import, export, jobs, dashboard) | **COMPLETE** (verified with Python 3.12 and SQLite; Docker/Postgres not runnable here) | 2026-12-11 |
| Prompt 6 — Trend analysis and frontend integration | **COMPLETE** (verified with Python 3.12/SQLite and a Vite production build; Docker/Postgres not runnable here) | 2026-12-11 |
| Prompt 7 — Polished SaaS analytics frontend | **COMPLETE** (route structure and Vite production build verified; live browser/API smoke test not run) | 2026-12-11 |
| Prompt 8 — Full frontend/backend integration | **COMPLETE** (live Django/SQLite, Vite proxy, import, polling, dashboard API, filters, and CSV export verified; Docker daemon unavailable) | 2026-12-11 |
| Prompt 9 — Quality and reliability pass | **COMPLETE** (backend suite, clean migrations, sample evaluation, CSV/1000-row/live export verified; Docker and browser blocked) | 2026-12-11 |
| Prompt 10 — Final submission preparation | **COMPLETE** (readme, ignore rules, Docker startup command, and final audit updated; Docker daemon/live browser remain blocked) | 2026-12-11 |
| Final runtime and Gemini verification | **COMPLETE** (PostgreSQL Compose stack healthy; 67 backend tests passed; live Gemini sample job completed) | 2026-12-11 |
| Next — GitHub publication | **WAITING** | Destination configured; GitHub write authentication is required to push local `main` |

> **Current state:** The Docker/PostgreSQL and live-provider limitations recorded in the historical Prompt 9/10 snapshots below were later resolved. The Compose app is running at `http://localhost:3000`; health returns `ok` for the application/database and `llm_configured: true`. The live `sample1.csv` Gemini job completed (5/5 processed, 0 failed, 8 classifications). The most recent verification and sample fixture updates are recorded in the final sections below.

## Prompt 10 — Final submission handoff (historical snapshot)

The checklist and verification results below describe the state at Prompt 10. Later runtime, PostgreSQL, Gemini, and frontend verification supersede its earlier blocked/not-run entries.

### Submission requirement checklist

| Requirement | Actual state |
|---|---|
| React 18 + Vite frontend | **Implemented**; routes for Overview, Themes, Reviews, Trends, Import |
| Django 5.1 + DRF backend | **Implemented**; Django 5.1.4 / DRF 3.15.2 |
| PostgreSQL 16 | **Configured** via Compose `postgres:16-alpine`; live startup unverified |
| Docker Compose one-command startup | **Configured**; `docker compose up --build`; live daemon unavailable |
| `GET /api/health` | **Implemented and tested** |
| `POST /api/import` multipart `file` | **Implemented and live-tested** with valid/invalid CSV |
| `GET /api/export/labels.csv` | **Implemented and live-tested** |
| Up to 1,000 reviews | **Implemented and live-tested** |
| Asynchronous classification | **Implemented** through database job plus daemon/worker startup |
| Export blocked until complete | **Implemented**: pending/processing `202`, failed/incomplete `409`, complete `200` |
| Exact export headers | **Verified**: `review_id,theme,sub_theme,sentiment` |
| Multiple themes/sub-themes | **Implemented** in normalized classifications |
| Positive/negative/neutral | **Implemented and constrained** |
| NONE handling | **Implemented** with null theme/sub-theme and neutral sentiment; no NONE theme row |
| Dynamic theme discovery | **Implemented**; runtime text/provider cues only, never `labels.csv` |
| Dashboard overview/themes/drill-down/reviews/filters | **Implemented** against real documented APIs |
| Trends, previous period, emerging issues | **Implemented** with transparent rules |
| Start without LLM key | **Implemented and verified** through deterministic fallback |
| Tests/documentation | **Implemented**; README and 60-test backend suite |

### Final run commands

Docker:

```bash
cd candidate_pack/starter
cp .env.example .env
docker compose up --build
```

Backend checks:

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
npm run dev -- --host 0.0.0.0 --port 3000
```

Evaluation:

```bash
curl -o my_labels.csv http://localhost:8000/api/export/labels.csv
cd candidate_pack
python3 check_labels.py my_labels.csv
```

The Docker and evaluation commands marked verified below were run only where the environment permitted.

### Final verification summary

**Passed**

- Django system check
- Clean SQLite migrations
- 60 backend tests
- Frontend production build
- Docker Compose configuration parse
- 300-review live import/classification/export in Django/SQLite
- 1,000-row live import: accepted in 0.289 s; completed in 11 s
- Supplied evaluator fallback metrics: theme precision `0.76`, recall `0.70`, F1 `0.73`, sentiment accuracy `0.76`
- No real API secrets or provider keys detected in source/example configuration

**Blocked**

- Docker daemon unavailable, so Postgres 16 containers and live Compose startup were not verified
- Live browser/E2E, responsive screenshot, and browser-console audit were not run
- No live LLM provider key was supplied, so live-provider quality was not measured
- Frontend lint/type/test scripts were not provided

### Submission files

- `candidate_pack/README.md`: prerequisites, setup, environment, Docker/local startup, API, tests, evaluation, limitations
- `candidate_pack/starter/.env.example`: complete variables and safe placeholders
- `candidate_pack/starter/.gitignore`: excludes `.env`, SQLite, caches, virtualenv, node_modules, build artifacts
- `candidate_pack/starter/backend/Dockerfile`: migrations then worker/API startup
- `candidate_pack/starter/backend/.dockerignore` and `starter/frontend/.dockerignore`: generated/local artifacts excluded from build contexts
- `PROJECT_CONTEXT.md`: living implementation and verification handoff

### Handoff

The app is submission-ready in source and has been verified locally with SQLite, Python 3.12, and Vite. Docker, PostgreSQL, live browser automation, and live provider quality remain environment-dependent next checks rather than unverified source claims.

## Prompt 9 — Quality and reliability report

### Backend

| Check | Result |
|---|---|
| `/tmp/asn-clootrack-py312/bin/python manage.py check` | **PASSED** — 0 issues |
| Full backend suite | **PASSED** — 60 tests |
| Clean-database migrations | **PASSED** — fresh SQLite database applied `0001`, `0002`, and `0003` successfully |
| Health, import, job status, classification, filters, trends, and export tests | **PASSED** |
| Multiple classifications, NONE handling, retries, and pending export tests | **PASSED** |
| 1,000-row import test | **PASSED** in the suite; live SQLite import also accepted 1,000 rows in 0.289 s and completed classification in 11 s |
| UTF-8, quoted commas/newlines, invalid UTF-8, duplicate IDs, malformed quoting, missing fields, and 1000-row tests | **PASSED** |
| Export header test | **PASSED** — exact header `review_id,theme,sub_theme,sentiment` |
| Pending export test | **PASSED** — non-200 while processing |

One strict CSV improvement was made: `csv.DictReader(..., strict=True)` plus `csv.Error` handling now converts malformed quoting into a clear `400` validation response instead of allowing parser exceptions. Valid import tests also explicitly mock the async starter hook to avoid SQLite table-lock tracebacks in the test runner.

### Supplied evaluation

Command:

```bash
cd candidate_pack
python3 check_labels.py /tmp/asn-quality-my-labels.csv
```

The export was generated from a fresh 300-review import using the real `/api/export/labels.csv` endpoint and the deterministic fallback because no API key was configured.

| Metric | Actual result |
|---|---|
| Theme precision | **0.76** |
| Theme recall | **0.70** |
| Theme F1 | **0.73** |
| Sentiment accuracy | **0.76** on 324 shared `(review, theme)` pairs |

Ground-truth labels were not altered. The evaluator also matched the strongest themes, including Delivery F1 0.75, Food Quality 0.80, App Experience 0.75, Customer Support 0.96, and NONE 1.00. Likely quality causes are the intentionally limited fallback cue lexicon and whole-clause/local-scope sentiment heuristics rather than a taxonomic hardcode. Live LLM quality was not evaluated because no provider key was available.

### Frontend

| Check | Result |
|---|---|
| `npm run build` | **PASSED** |
| Frontend lint/type-check/tests | **NOT AVAILABLE** — `package.json` has only `dev` and `build` scripts |
| Route/build/API integration smoke checks | **PASSED** in earlier live Django/Vite checks |
| Responsive/accessibility/browser audit | **NOT RUN** — no browser automation or Docker browser service used |

The frontend retains the existing Tailwind/Recharts/React Router/TanStack Query architecture. No console/build regression was introduced by the quality pass.

### Docker/runtime

| Check | Result |
|---|---|
| `docker compose config --quiet` | **PASSED** |
| Compose Postgres 16/healthcheck/backend/frontend wiring | **CONFIGURATION VALIDATED** |
| Docker service startup and service health | **BLOCKED** — Docker daemon unavailable |
| App start without LLM key | **PASSED** — verified locally; fallback remains operational |
| Environment documentation and secret audit | **PASSED** — `.env.example` contains placeholders only |

Internal Docker networking is configured as frontend proxy `API_TARGET=http://backend:8000`; external browser access remains host port `${WEB_PORT:-3000}`. Database/provider secrets remain server/container-side.

### Outstanding failures and known limitations

1. Docker daemon unavailable, so PostgreSQL container startup and browser automation were not run.
2. No live LLM provider key was available; evaluator score reflects the deterministic fallback.
3. Frontend lint/type/test scripts are absent.
4. Browser-console, responsive viewport, and accessibility automation remain unperformed.
5. The fallback can mislabel novel taxonomy and incidental context; it is explicitly identified as weaker than an LLM.

### Exact next task

Final submission review: verify Docker/PostgreSQL and the live browser journey on the evaluator environment, replace the fallback only if live credentials are supplied, and confirm README submission details and repository secret hygiene.

## Prompt 8 — Full frontend/backend integration

### Verified integration status

The frontend and backend are connected through real API calls. The live local journey was verified using Django/Python 3.12 and SQLite:

1. `GET /api/health` returned `200 {status:"ok",database:"ok",llm_configured:false}`.
2. Vite served the app locally and proxied `/api` to Django successfully.
3. Uploaded `candidate_pack/data/reviews.csv` through `POST /api/import`; accepted `300` reviews with HTTP `202`.
4. Polled `GET /api/jobs/1`; the job changed from `pending` to `completed` at `300/300` processed with `438` classification rows.
5. Verified real `/api/overview`, `/api/themes`, `/api/reviews`, `/api/trends`, and theme-filter responses through Django and the Vite proxy.
6. Downloaded `GET /api/export/labels.csv`; response was `200 text/csv`, filename `labels.csv`, exact header `review_id,theme,sub_theme,sentiment`.
7. Verified invalid `.md` upload returned `400` with `File must be a CSV.`.
8. Verified invalid trend granularity returns a clear `400` JSON response.

Docker/PostgreSQL and a real browser automation/screenshot pass were not run because the Docker daemon was unavailable.

### API mismatches fixed

- Centralized browser API URL handling in `src/lib/api.js`; relative `/api` is the default and `VITE_API_BASE_URL` is optional.
- Replaced direct ad hoc fetch assumptions with TanStack Query hooks for overview, themes, theme detail, reviews, trends, health, imports, jobs, and export.
- Added review sub-theme options sourced from `GET /api/themes/{theme_id}` instead of a free-text filter.
- Added trends sub-theme options sourced from theme detail.
- Added URL-initialized review theme/sub-theme filters for theme drill-down links.
- Added import job polling at 2 seconds and stop behavior through `useJob` terminal-status detection.
- Added completion invalidation for overview, themes, reviews, and trends.
- Added completed-only CSV export UI; export mutation safely parses non-CSV JSON `202/409/404` responses and reports the backend message.
- Preserved real backend response field names: `progress`, `processed_count`, `failed_count`, `review_count`, `count/results/next/previous`, and trend `comparison/current/previous`.
- Added `VITE_API_BASE_URL` and Compose environment wiring for explicit origin configuration.

### Centralized API behavior

- Default API origin is same-origin `/api`; Vite proxies `/api` to `API_TARGET`/Django.
- Docker frontend uses `API_TARGET=http://backend:8000` and no browser database/provider secrets.
- Optional `VITE_API_BASE_URL` supports an explicit backend origin; cross-origin deployments must provide CORS policy.
- JSON and text errors are normalized into useful `Error` messages.
- Export uses a blob download and handles non-200 responses without navigating away or showing partial CSV.

### Changed files

| Path | Change |
|---|---|
| `candidate_pack/starter/frontend/src/lib/api.js` | Central API base URL, JSON/text fetch handling, blob export download. |
| `candidate_pack/starter/frontend/src/lib/queries.js` | TanStack Query hooks, terminal job polling, cache invalidation, import/export mutations. |
| `candidate_pack/starter/frontend/vite.config.js` | Local backend proxy default changed to `127.0.0.1:8000`. |
| `candidate_pack/starter/frontend/src/pages/Import.jsx` | Polling/status UI, completion invalidation, completed-only export download, safe invalid-upload feedback. |
| `candidate_pack/starter/frontend/src/pages/Reviews.jsx` | API-fed sub-theme options, URL filter initialization, real pagination/filter query parameters. |
| `candidate_pack/starter/frontend/src/pages/Trends.jsx` | API-fed theme/sub-theme controls and real backend trend responses. |
| `candidate_pack/starter/frontend/src/pages/Themes.jsx` | Sub-theme links drill into real review filters. |
| `candidate_pack/starter/.env.example` | Added safe `VITE_API_BASE_URL=` placeholder. |
| `candidate_pack/starter/docker-compose.yml` | Added frontend `VITE_API_BASE_URL` environment wiring. |
| `candidate_pack/README.md` | Documented same-origin proxy, explicit API origin, and CORS limitation. |
| `PROJECT_CONTEXT.md` | Added verified integration checkpoint. |

### Commands and results

| Command | Result |
|---|---|
| Django `manage.py migrate --noinput` | **PASSED** on local SQLite |
| Django `manage.py test reviews.tests -v 1` | **PASSED** — 56 tests |
| `npm run build` | **PASSED**; Vite production build completed with only a bundle-size advisory |
| `GET /api/health` | **PASSED** — `200` local service/database health |
| Sample CSV import | **PASSED** — `202`, job 1 accepted 300 rows |
| Job polling | **PASSED** — reached `completed`, 300/300 processed, 438 classification rows |
| Overview/themes/reviews/trends/filter proxy checks | **PASSED** using real SQLite data |
| Labels CSV export | **PASSED** — `200 text/csv`, exact headers |
| Invalid upload | **PASSED** — `400 File must be a CSV.` |
| Invalid trend granularity | **PASSED** — clear `400` JSON |
| Docker Compose/PostgreSQL/live browser | **NOT RUN** — Docker daemon unavailable |

### Remaining issues

1. PostgreSQL/container networking and browser automation remain unverified locally.
2. Live LLM providers were not called; the verified import used the documented deterministic fallback with no API key.
3. Browser-wide CORS is intentionally avoided by default through the Vite proxy; explicit cross-origin `VITE_API_BASE_URL` deployments must configure CORS.

### Exact next task

Final end-to-end verification in Docker/PostgreSQL: start Compose, run migrations and smoke tests, perform browser import → poll → overview/themes/reviews/trends/export journey, and fix any container-only contract or networking mismatch.

## Prompt 7 — Polished analytics frontend

### Routes and pages

| Route | Page | Purpose |
|---|---|---|
| `/` | Overview | Portfolio metrics, positive/negative/neutral distribution, main themes, latest processing status, and recent reviews. |
| `/themes` | Themes | Theme directory, selectable theme, sub-theme table, and theme review volume. |
| `/reviews` | Reviews | Search and filters for theme, sub-theme, sentiment, date range, pagination, and readable review details. |
| `/trends` | Trends | Volume/sentiment charts, period comparison metrics, theme trend lines, and emerging-issue signals. |
| `/import` | Import | Drag-free accessible file control, CSV validation feedback, upload mutation, and live job status/polling. |

Unknown routes redirect to `/`.

### Reusable components

- `components/Layout.jsx`: responsive sidebar/top navigation, Zesto workspace identity, and route outlet.
- `components/ui.jsx`: `PageHeader`, `Card`, `CardHeader`, `MetricCard`, skeleton/loading, empty, error/retry, and status badges.
- `pages/*`: route-level composition and data fetching.
- `lib/api.js`: shared JSON API error handling.
- `lib/queries.js`: TanStack Query hooks for overview, themes, detail, reviews, trends, health, import, and jobs.

### Design-system decisions

- Neutral canvas (`#f7f8fa`), white surfaces, restrained `#e6e8ec` borders, dark ink typography, and restrained indigo accent (`#5b5ce2`).
- Consistent 8/12/16/20/24px Tailwind spacing.
- Compact 5px-to-6px control radii and 8px cards; no decorative gradients, blobs, or excessive elevation.
- Recharts uses neutral grids, restrained line/stack colors, legends, tooltips, and accessible text labels.
- Desktop-first layout with a 224px navigation rail; tablet/mobile navigation becomes horizontal and grids collapse.

### API integration status

- Overview: `GET /api/overview`, `GET /api/themes`, `GET /api/reviews`.
- Themes: `GET /api/themes`, `GET /api/themes/{theme_id}`.
- Reviews: `GET /api/reviews` with documented pagination/search/filter query parameters.
- Trends: `GET /api/trends` with date/granularity/theme/sub-theme parameters.
- Import: `POST /api/import` multipart field `file`; `GET /api/jobs/{job_id}` polling.
- Health is not currently shown by the layout, but Overview and error states use API availability through requests.

No hardcoded production metrics or chart arrays remain. Local UI state contains only form and presentation state.

### Dependencies changed

- Added `react-router-dom`, `@tanstack/react-query`, `lucide-react`, Tailwind CSS/PostCSS/Autoprefixer, and Recharts.
- Added Tailwind configuration and a small global design-system stylesheet.
- No TypeScript migration was performed because the existing starter is JSX.
- shadcn/Radix primitives were not added; reusable Tailwind components provide the same local primitive pattern without unnecessary generated infrastructure.

### Changed files

| Path | Change |
|---|---|
| `candidate_pack/starter/frontend/src/App.jsx` | React Router route definitions. |
| `candidate_pack/starter/frontend/src/main.jsx` | BrowserRouter and TanStack Query client bootstrap. |
| `candidate_pack/starter/frontend/src/index.css` | Tailwind and restrained global styles. |
| `candidate_pack/starter/frontend/src/components/Layout.jsx` | Responsive dashboard shell/navigation. |
| `candidate_pack/starter/frontend/src/components/ui.jsx` | Shared cards, metrics, skeleton, empty, error, and badges. |
| `candidate_pack/starter/frontend/src/lib/api.js` | Shared API fetch/error handling. |
| `candidate_pack/starter/frontend/src/lib/queries.js` | TanStack Query server-state hooks. |
| `candidate_pack/starter/frontend/src/pages/Overview.jsx` | Overview page. |
| `candidate_pack/starter/frontend/src/pages/Themes.jsx` | Theme directory/drill-down. |
| `candidate_pack/starter/frontend/src/pages/Reviews.jsx` | Search/filter/pagination review table. |
| `candidate_pack/starter/frontend/src/pages/Trends.jsx` | Trends charts and comparisons. |
| `candidate_pack/starter/frontend/src/pages/Import.jsx` | CSV upload and job status UI. |
| `candidate_pack/starter/frontend/tailwind.config.js` | Tailwind design tokens/content paths. |
| `candidate_pack/starter/frontend/postcss.config.js` | Tailwind/PostCSS build setup. |
| `candidate_pack/README.md` | Added dashboard routes. |

### Commands and results

| Command | Result |
|---|---|
| `npm install react-router-dom @tanstack/react-query lucide-react recharts` | **PASSED**; dependencies/lockfile updated |
| `npm install -D tailwindcss postcss autoprefixer` | **PASSED** |
| `npm run build` | **PASSED**; Vite completed the dashboard production build. A 500 KB chunk-size advisory remains due to the chart/router bundle, not a build failure. |
| Frontend lint/tests | **NOT AVAILABLE** — package scripts contain only `dev` and `build`; no frontend test/lint runner was present. |
| Live browser/API and Docker smoke test | **NOT RUN** — Docker daemon unavailable. |

### Known gaps

1. The frontend has not yet been smoke-tested against a running Django/PostgreSQL service.
2. Review sub-theme filtering is a text input rather than an API-fed sub-theme selector because the documented sub-theme filter accepts ID/slug/name and theme detail provides sub-themes.
3. The overview "recent reviews" endpoint limit is handled with `page_size=5`; the backend supports it.
4. No live screenshot/responsive browser audit was performed.

### Exact next task

Connect and verify the full app: start Django/PostgreSQL and Vite, smoke-test every route, validate import → job → export/review/trends flow, add a final responsive browser pass, and fix contract mismatches found under the running stack.

## Prompt 6 — Trend analysis

### Endpoint contract

`GET /api/trends`

Query parameters:

- `start`: optional ISO `YYYY-MM-DD`; defaults to the latest dataset date minus 29 days, bounded by dataset coverage.
- `end`: optional ISO `YYYY-MM-DD`; defaults to the latest imported review date.
- `granularity`: `day`, `week`, or `month`; default `month`.
- `theme`: optional theme ID, slug, or name.
- `sub_theme`: optional sub-theme ID, slug, or name, scoped to the selected theme when supplied.

Example:

```json
{
  "range": {"start": "2026-01-12", "end": "2026-02-10", "granularity": "month"},
  "previous_range": {"start": "2025-12-14", "end": "2026-01-11"},
  "time_series": [{"period": "2026-01-01", "volume": 3, "positive": 1, "negative": 2, "neutral": 0}],
  "theme_trends": [{"theme": "Delivery", "series": [{"period": "2026-01-01", "volume": 2, "negative": 2, "negative_rate_pct": 100.0}], "review_count": 2, "negative_count": 2}],
  "comparison": {
    "negative_review_count_change": 2,
    "negative_sentiment_rate_change_pp": 50.0,
    "current": {"review_count": 6, "negative_count": 4, "negative_rate_pct": 66.67},
    "previous": {"review_count": 3, "negative_count": 1, "negative_rate_pct": 33.33}
  },
  "emerging_issues": []
}
```

Sparse periods are included with zero volume/sentiment. Empty datasets return `200` with null ranges and empty series. Invalid dates, ranges, granularity, theme, or sub-theme return `400`.

### Metric definitions

- **Review volume:** distinct reviews with `review_date` inside the period and optional theme/sub-theme filters.
- **Sentiment count:** distinct `(review_id, sentiment)` pairs. A review with distinct positive and negative themes can contribute to both buckets; this is a classification-sentiment count, not a mutually exclusive single sentiment per review.
- **Negative review count:** distinct reviews with at least one negative ordinary classification in the period/filter.
- **Negative sentiment rate:** `negative_review_count / review_volume * 100`, in percent.
- **Negative count change:** `current negative count - previous negative count`, in reviews.
- **Negative rate change:** `current negative rate - previous negative rate`, in percentage points (`pp`), not percent relative change.

The immediately preceding period is inclusive and equal-duration in calendar days: `duration = end - start + 1`; `previous_end = start - 1`; `previous_start = previous_end - duration + 1`.

### Emerging issue rule

A theme is labeled a **potential emerging issue** only when all of the following hold:

1. It has at least 2 negative reviews in the current period.
2. Negative count increased by at least 1 versus the equal-duration previous period.
3. Negative rate increased by at least 10 percentage points, or it moved from 0 to at least 2 negative reviews.

The response includes the exact rule and explicitly states that the signal is descriptive, not statistically certain.

### Frontend changes

- Replaced the health-only React stub with a Trends page.
- Added Recharts line and stacked-bar charts for volume and sentiment.
- Added date, granularity, theme, and sub-theme controls.
- Added current/previous metrics and emerging-issue cards.
- Loading, empty, backend health, and API error states are shown.

### Changed files

| Path | Change |
|---|---|
| `candidate_pack/starter/backend/reviews/services/trends.py` | Date-range, sparse-bucket, filter, period-comparison, theme-trend, and emerging-rule aggregation. |
| `candidate_pack/starter/backend/reviews/views.py` | Added `GET /api/trends` validation and response assembly. |
| `candidate_pack/starter/backend/reviews/urls.py` | Added the trends route. |
| `candidate_pack/starter/backend/reviews/tests/test_api.py` | Added 8 trends tests for defaults, boundaries, previous periods, empty data, filters, sparse periods, validation, and emerging issues. |
| `candidate_pack/starter/frontend/src/App.jsx` | Replaced the health stub with the real trends dashboard. |
| `candidate_pack/starter/frontend/package.json` | Added Recharts. |
| `candidate_pack/starter/frontend/package-lock.json` | Updated frontend dependency lock. |
| `candidate_pack/README.md` | Documented `/api/trends` and trend chart behavior. |
| `PROJECT_CONTEXT.md` | Added Prompt 6 checkpoint. |

### Tests and results

| Command | Result |
|---|---|
| `manage.py makemigrations --check --dry-run` | **PASSED** — no model/migration changes |
| `manage.py check` | **PASSED** — 0 issues |
| `manage.py test reviews.tests -v 1` | **PASSED** — 56 tests |
| `npm run build` | **PASSED**; Vite build completed with a chunk-size advisory |
| Docker Compose/Postgres live smoke test | **NOT RUN** — Docker daemon unavailable |

### Known limitations

1. Trends use imported `Review.review_date` (day precision); timestamps are not stored separately.
2. Missing review dates cannot exist under the current model because `review_date` is required.
3. The sample uses classifications with one or multiple themes; positive/negative/neutral counts may overlap for a review with mixed sentiments.
4. Emerging issues are transparent descriptive signals and do not imply statistical significance.

### Exact next task

Frontend polish: improve dashboard navigation/layout, responsive chart sizing, accessibility, loading/empty/error presentation, and visible theme drill-down navigation.

## Prompt 5 — API workflow

### Endpoint inventory

| Endpoint | Status/response contract |
|---|---|
| `GET /api/health` | `200` with `status`, `database`, `llm_configured`; `503` when database unavailable. |
| `POST /api/import` | Multipart field `file`; validates UTF-8 CSV, required columns, 5 MB and 1,000-row limits, malformed dates/ratings, duplicate IDs. Creates a job and starts background classification; returns `202` with `{job,message}`. |
| `GET /api/jobs/{job_id}` | `200` with stable job fields: `id`, `status`, `review_count`, `processed_count`, `failed_count`, `classification_count`, `progress`, `llm_configured`, safe `error`, and timestamps. Unknown IDs return `404`. |
| `GET /api/export/labels.csv` | `202` while pending/processing, `409` for failed or incomplete completion, `200 text/csv` with download filename `labels.csv` once complete. Exact headers: `review_id,theme,sub_theme,sentiment`. |
| `GET /api/overview` | JSON aggregate counts for reviews, classified reviews, classifications, themes, NONEs, sentiment totals, and latest job. |
| `GET /api/themes` | JSON list with theme ID/name/slug, distinct review count, and positive/negative/neutral counts. |
| `GET /api/themes/{theme_id}` | Theme detail plus sub-theme IDs/names/slugs/distinct review counts. |
| `GET /api/reviews` | DRF `count/next/previous/results` pagination. Supports `search`, `theme`, `sub_theme`, `sentiment`, `date_from`, `date_to`, `city`, `platform`, `rating`, `page`, and `page_size` (20 default, 100 max). |

Import aliases adapt to `review_id`/`id`/`external_id`, date/`review_date`/`timestamp`/`created_at`, and `review_text`/`text`/`review`/`content`. City/platform default to `Unknown`; missing rating defaults to 3.

### Implementation

- Added `reviews/serializers.py` for import-row validation and safe job serialization.
- Added `reviews/services/import_csv.py` for CSV encoding, header, size, row, date, rating, and duplicate validation.
- Expanded `reviews/views.py` with import, job status, export, overview, theme, theme-detail, and paginated review APIs.
- Expanded `reviews/urls.py` with the endpoint routes.
- Added `ProcessingJob.failed_count` and migration `0003_processingjob_failed_count.py`.
- Import starts the existing database-backed classifier in a daemon thread; the Docker `process_jobs --loop` worker remains the persistent architecture.
- Export is latest-job-gated and refuses failed or incomplete completed jobs instead of silently returning partial output.
- Dashboard queries use distinct review counts and classification aggregate counts; review detail uses prefetching to avoid classification N+1 queries.
- No runtime code reads `data/labels.csv`.

### Changed files

| Path | Change |
|---|---|
| `candidate_pack/starter/backend/reviews/serializers.py` | Import-row and job serializers. |
| `candidate_pack/starter/backend/reviews/services/import_csv.py` | Validated multipart CSV ingestion. |
| `candidate_pack/starter/backend/reviews/views.py` | All API endpoint implementations. |
| `candidate_pack/starter/backend/reviews/urls.py` | API route inventory. |
| `candidate_pack/starter/backend/reviews/models.py` | Added `ProcessingJob.failed_count`. |
| `candidate_pack/starter/backend/reviews/migrations/0003_processingjob_failed_count.py` | Failed-count migration. |
| `candidate_pack/starter/backend/reviews/services/classification.py` | Worker failure tracking and retry counter reset. |
| `candidate_pack/starter/backend/reviews/tests/test_api.py` | Import, job, export, processing, overview, theme, review filter, and pagination tests. |
| `candidate_pack/README.md` | Added API quick reference and examples. |
| `PROJECT_CONTEXT.md` | Added Prompt 5 checkpoint. |

### Tests and results

| Command | Result |
|---|---|
| Python 3.12 full `requirements.txt` install | **PASSED** |
| `manage.py makemigrations --check --dry-run` | **PASSED** — no missing migrations |
| `manage.py migrate --noinput` | **PASSED** with SQLite |
| `manage.py check` | **PASSED** — 0 issues |
| `manage.py test reviews.tests -v 2` | **PASSED** — 48 tests |
| Docker Compose/Postgres and live-provider smoke tests | **NOT RUN** — Docker daemon unavailable; no live API credentials used |

API coverage includes valid/invalid imports, duplicate IDs, size/extension/schema behavior, job status, pending/failed/completed exports, fallback processing, overview, theme drill-down, paginated search, filters, and invalid filter values.

### Known gaps

1. PostgreSQL startup and real Docker worker concurrency remain unverified locally.
2. Live OpenAI/Anthropic/Gemini/Groq calls were not smoke-tested without credentials.
3. Import accepts a missing rating by defaulting to 3 and missing city/platform as `Unknown`; evaluators should supply the normal sample schema.
4. Trend analytics and date-window comparisons are not implemented.

### Exact next task

Implement trend analytics: equal-duration date-window metrics, negative count/rate deltas, theme-level movement, date bounds derived from review data, and stable JSON response contracts.

## Phase history

| Prompt | Result |
|---|---|
| 1–3 | Repository inspected; ADR, core models, migrations, environment configuration, Compose Postgres setup, health endpoint, and foundation tests implemented. |
| 4 | Classification providers, structured schemas, NONE rules, deterministic fallback, theme normalization/persistence, batch orchestration, worker command, and classifier tests completed. |
| 5 | Import/export/job API endpoints are the next exact task. |

---

## Prompt 4 — Classification engine

### Implemented design

The engine uses the existing normalized `ReviewClassification` model and never creates a fake NONE theme.

- **NONE rule:** `reviews/services/none_filter.py` marks empty/whitespace text, symbol/emoji-only text, filler such as `ok`, `hmm`, `hello`, `thanks`, URLs/phone-only text, repeated-character spam, and short keyboard-smash text as unclassifiable.
- **Provider interface:** `reviews/llm/base.py` defines `ClassificationProvider` and `get_classification_provider()`.
- **Providers:** OpenAI-compatible (OpenAI/Groq), Anthropic Messages HTTP, and Gemini REST clients. Provider/model/key/timeout/retry settings come from environment variables.
- **Structured output:** Pydantic models in `reviews/llm/schemas.py` require `review_id`, allowed sentiment values, non-empty theme names, and reject ordinary `NONE`/`NONE` sub-theme labels.
- **Fallback:** `FallbackProvider` is a deterministic cue-based local classifier. It is explicitly weaker than an LLM: it uses a small vernacular cue lexicon, no gold-label/taxonomy file, and capped label output. It keeps jobs operational without API keys.
- **Theme discovery:** Provider/fallback output is dynamically resolved by normalized names and slugs. `ThemeRegistry` merges case/slug-equivalent names, repeated slugs, and common generic suffix variants while preserving dynamic unseen themes.
- **Sentiment:** The fallback now evaluates a clause near each matched theme cue instead of applying the same whole-review sentiment to every theme.
- **Persistence:** `persist_labels()` replaces a review's prior ordinary/ NONE state atomically and is safe to rerun. Duplicate theme/sub-theme pairs are collapsed. `persist_none()` removes ordinary labels and creates one neutral NONE row.
- **Batch/job orchestration:** Reviews are NONE-filtered locally, processed in configurable batches, missing provider results fall back, provider failures fall back per batch, and job counters/status are updated. `process_jobs` claims pending jobs and supports `--once`, `--loop`, `--job-id`, and `--poll-seconds`.

### Environment variables

- Provider keys: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`
- Provider settings: `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`
- Worker settings: `CLASSIFY_BATCH_SIZE`, `CLASSIFY_POLL_SECONDS`

All keys remain empty in `.env.example`; no real secrets are committed.

### Changed files

| Path | Change |
|---|---|
| `candidate_pack/starter/backend/config/settings.py` | Added timeout/retry settings and provider-specific key detection for accurate `LLM_CONFIGURED`. |
| `candidate_pack/starter/.env.example` | Added timeout/retry variables and safe database placeholders. |
| `candidate_pack/starter/backend/reviews/llm/base.py` | Added override-aware provider/key factory behavior. |
| `candidate_pack/starter/backend/reviews/llm/schemas.py` | Added `NONE` sub-theme rejection and structured field validation. |
| `candidate_pack/starter/backend/reviews/llm/fallback.py` | Added deterministic fallback with theme-local clause sentiment. |
| `candidate_pack/starter/backend/reviews/services/none_filter.py` | Expanded documented NONE/spam rule. |
| `candidate_pack/starter/backend/reviews/services/theme_discovery.py` | Improved name normalization and practical theme/slug merge behavior. |
| `candidate_pack/starter/backend/reviews/tests/test_classification.py` | Added/updated provider, sentiment, invalid payload, and fallback tests. |
| `PROJECT_CONTEXT.md` | Added the Prompt 4 classifier checkpoint. |

---

## Gemini provider and final runtime checkpoint

### Current implementation

- Gemini requests use Google's `x-goog-api-key` HTTP header; the key is no longer placed in the request URL.
- The default Gemini model is `gemini-4-hydrogen`. Google currently documents structured output support and availability on free and paid API tiers. Quotas/account requirements can vary; review current [model guidance](https://ai.google.dev/gemini-api/docs/choosing-a-model) and [pricing](https://ai.google.dev/gemini-api/docs/pricing) before large imports.
- The key is configured only in the ignored `candidate_pack/starter/.env`: `GEMINI_API_KEY=...`, with `LLM_PROVIDER=gemini` and `LLM_MODEL=gemini-4-hydrogen`. Create it at [Google AI Studio API keys](https://aistudio.google.com/apikey). Recreate the API and worker containers after changing `.env`.
- No key is required to start or use the deterministic local fallback. This environment has no Gemini key; therefore live Gemini authentication, quotas, and classification quality remain unverified.

### Changed files

| Path | Change |
|---|---|
| `candidate_pack/starter/backend/reviews/llm/gemini_provider.py` | Set the current documented default model and send the API key in `x-goog-api-key`. |
| `candidate_pack/starter/backend/reviews/tests/test_gemini_provider.py` | Added a mocked request test for model selection, secret-header placement, and structured response parsing. |
| `candidate_pack/starter/.env.example` | Updated the Gemini default-model note; no secret values added. |
| `candidate_pack/README.md` | Updated the official key URL, model configuration, and free/paid tier guidance. |
| `PROJECT_CONTEXT.md` | Recorded this checkpoint. |

### Verification

| Check | Result |
|---|---|
| `docker compose exec -T backend python manage.py check` | **PASSED** — no issues. |
| `docker compose exec -T backend python manage.py test reviews.tests -v 1` | **PASSED** — all 66 tests, including the mocked Gemini HTTP contract and PostgreSQL claim-concurrency test. |
| `GET http://127.0.0.1:8000/api/health` | **PASSED** — `{"status":"ok","database":"ok","llm_configured":false}`. |
| Live Gemini API request | **NOT RUN** — no Gemini key configured. |
| Existing browser journey, frontend build, sample-data processing, and fallback evaluation | Previously passed as recorded in the preceding handoff; not rerun for this provider-only change. |

### Final handoff

The Compose application remains available at `http://localhost:3000`; API health is at `http://127.0.0.1:8000/api/health`. The supplied `reviews.csv` is loaded and classified using the fallback; `labels.csv` remains evaluation-only. To enable Gemini, create a key at Google AI Studio, place it in `candidate_pack/starter/.env`, set the provider/model variables above, and run `docker compose up -d --force-recreate backend worker` from `candidate_pack/starter`. Do not share or commit the key.

**Next exact task:** add a Gemini key to the local ignored `.env`, then import a small CSV and verify the worker's live Gemini response before processing the full dataset.

---

## Duplicate sample import feedback

The supplied `reviews.csv` had already been seeded into PostgreSQL. Re-uploading it is correctly rejected because its review IDs already exist; the API returned structured `duplicate_ids` details, which the frontend had previously coerced to the unhelpful string `[object Object]`.

- Added `frontend/src/lib/api-errors.js` as a shared frontend API error formatter. Duplicate imports now explain that review IDs already exist and that a CSV with new IDs is needed; nested validation errors are rendered as readable text. Export errors use the same formatter. The Import page now labels the error state "Import failed" rather than "Unable to load this view."
- Added focused Node tests for duplicate-ID and nested validation responses.
- `node --test src/lib/api-errors.test.js`: **2 passed**.
- `npm run build`: **passed**.
- Rebuilt the Compose frontend; `http://localhost:3000` returned **HTTP 200**. API health remains `ok`, database `ok`, and `llm_configured: true`.
- Changed `frontend/src/lib/api.js`, `frontend/src/components/ui.jsx`, and `frontend/src/pages/Import.jsx` to use the formatter and contextual error title.
- No Gemini API request was triggered by this fix.

**Next step:** refresh the Import page and use a small CSV containing new review IDs to test a Gemini-backed job. The existing sample remains loaded.

## Import test fixtures

Added `candidate_pack/data/sample1.csv` through `sample5.csv`, five reviews each (25 total). They cover mixed review sentiment, multiple issues in a review, unfamiliar issue content, and unclassifiable short/noise entries. All use the import endpoint's expected header schema and unique `SAMPLEn-NNN` IDs, separate from the seeded dataset and each other.

Validation parsed all five files as UTF-8 CSV, checked the exact header order, row counts, non-empty review text, ISO dates, and global ID uniqueness: **passed**. Fixture validation itself did not trigger an import; the later live Gemini test is recorded below.

## Live Gemini sample import and transport recovery

- The first `sample1.csv` submission created job 8, but the worker failed on a transient `httpx.ConnectError` (`No address associated with hostname`). Re-uploading correctly returned a duplicate-ID validation error because those five review rows had already been stored.
- Fixed `GeminiProvider` to convert `httpx.RequestError` transport failures into the provider error type, allowing configured retries and the existing per-batch fallback rather than failing the whole job. Added a unit test for this behavior.
- Isolated provider credentials in classification tests so a developer's real `.env` key cannot cause normal test runs to make live provider calls.
- `manage.py check`: **passed**. Full PostgreSQL backend suite with provider keys disabled for the test process: **67 passed**.
- Retried job 8 with `process_jobs --job-id 8 --once`: **completed**, 5/5 reviews processed, 0 failed, 8 classifications. Persisted output includes per-issue sentiments and one NONE row; worker logs for the retry contained no provider error.
- Gemini is now live-verified for this five-review job. No key values are recorded here.

**Next step:** upload `sample2.csv` through `sample5.csv` one at a time; do not re-upload `sample1.csv` because its reviews are already stored.

## GitHub publication handoff

- Initialized the workspace repository on branch `main`; committed the submission as `2a0f481` (`Prepare Zesto Review Insights submission`).
- Staged 83 project files, including source, tests, docs, sample datasets, and `PROJECT_CONTEXT.md`. Verified `candidate_pack/starter/.env` is ignored/not staged, generated artifacts are excluded, and no known API-key patterns occur in staged files.
- Configured `origin` as the user-provided `https://github.com/ShonWaghchoure/clootrack-asn.git`. The GitHub repository exists and is public, but has no branches yet.
- Push is **not complete**: unauthenticated GitHub receive-pack returned HTTP 401 and the Git transport attempt timed out. No remote branch or successful push was confirmed.

**Next exact task:** authenticate GitHub locally, then run `git push -u origin main` from the workspace. Do not send a token or password in chat.

### Tests and results

| Command | Result |
|---|---|
| Python 3.12 full `requirements.txt` install | **PASSED** in `/tmp/asn-clootrack-py312` |
| `/tmp/asn-clootrack-py312/bin/python manage.py makemigrations --check --dry-run` | **PASSED** — no missing migrations |
| `/tmp/asn-clootrack-py312/bin/python manage.py check` | **PASSED** — 0 issues |
| `/tmp/asn-clootrack-py312/bin/python manage.py test reviews.tests -v 2` | **PASSED** — 31 tests |
| Docker Compose/Postgres verification | **NOT RUN** — Docker daemon unavailable |

Test coverage includes multiple themes/sentiments, NONE handling, unseen themes, invalid Pydantic output, no-key fallback, provider/key mismatch fallback, idempotent reruns, and partial batch provider failure.

### Limitations

1. The deterministic fallback does not have dynamic LLM-level discovery accuracy and is intentionally identified in job `error` text.
2. No live external provider calls or Docker/Postgres service calls were made.
3. Provider HTTP responses are retried and normalized, but upstream API credentials/models must be supplied in environment variables.

### Exact next task

Implement the API endpoints: `POST /api/import` using multipart field `file`, `GET /api/export/labels.csv` with pending/ready/failed status behavior, and any minimal job-status response needed to expose the existing `ProcessingJob` lifecycle.

---

## Prompt 3 — What was implemented

### Models (`candidate_pack/starter/backend/reviews/models.py`)

| Model | Role |
|---|---|
| **ProcessingJob** | Import/classify lifecycle. Status choices: `pending` \| `processing` \| `completed` \| `failed`. Counts (`review_count`, `processed_count`, `classification_count`), `error`, `llm_configured`, timestamps. `progress_pct` is a **derived property** (not stored). |
| **Review** | Imported row: `external_id` (CSV `review_id`, unique), `review_date`, `city`, `platform`, `rating` (1–5 check constraint), `review_text`, FK → job, `created_at` / `updated_at`. |
| **Theme** | Dynamically discovered `name` + unique `slug` and case-insensitive unique name. **Not** seeded from `labels.csv`. No NONE theme row. |
| **SubTheme** | FK → Theme; unique `(theme, slug)` and `(theme, name)`. |
| **ReviewClassification** | Multi per review. FK theme required when classified; sub_theme optional; sentiment ∈ {positive, negative, neutral}. |

**NONE handling (deviation from ADR-003 Theme sentinel):** Unclassifiable reviews use `is_none=True` with **null** `theme` / `sub_theme` and `sentiment=neutral`. Export helpers `export_theme` / `export_sub_theme` return `"NONE"`. No Theme named NONE is created. DB check constraint enforces none XOR theme; unique constraint allows at most one NONE row per review.

### Endpoint implemented

| Endpoint | Behavior |
|---|---|
| **`GET /api/health`** | Runs `SELECT 1`. `200` → `{status: "ok", database: "ok", llm_configured: bool}`. On DB failure → `503` → `{status: "unavailable", database: "unavailable", llm_configured: bool}`. No secrets or stack traces. |

Import / export / classification APIs: **not implemented yet**.

### Migration

- `reviews/migrations/0001_initial_core_models.py` — creates all five models, indexes, and constraints.
- `reviews/migrations/0002_add_review_updated_at_and_theme_name_unique.py` — adds `Review.updated_at` and a case-insensitive unique theme-name constraint.

### Configuration

- `config/settings.py` — env-driven `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL` (Compose Postgres; SQLite fallback), `DB_CONN_MAX_AGE`, `DATABASE_SSL_REQUIRE`, LLM settings (`LLM_CONFIGURED`, `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`), `CLASSIFY_BATCH_SIZE` / `CLASSIFY_POLL_SECONDS`. App starts with empty LLM keys.
- `.env.example` — documents the above (placeholders only; no real secrets).
- Compose targets Postgres 16 and now reads `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `DATABASE_URL` inputs from `.env`; defaults are development-only placeholders. Docker/Postgres was **not runnable here** because the Docker daemon was unavailable.

### Tests

- `reviews/tests/test_models.py` — uniqueness, rating constraint, multi-classification, NONE without Theme row, sub-theme ownership, duplicates.
- `reviews/tests/test_health.py` — 200 shape, database-unavailable 503 shape, `llm_configured` true/false via override, no secret or error leakage.

### Files changed (Prompt 3)

| Path | Change |
|---|---|
| `candidate_pack/starter/backend/reviews/models.py` | Core models |
| `candidate_pack/starter/backend/reviews/migrations/0001_initial_core_models.py` | Initial migration |
| `candidate_pack/starter/backend/reviews/migrations/0002_add_review_updated_at_and_theme_name_unique.py` | Review timestamp and theme-name uniqueness migration |
| `candidate_pack/starter/backend/reviews/views.py` | Hardened health |
| `candidate_pack/starter/backend/config/settings.py` | Env-safe settings |
| `candidate_pack/starter/docker-compose.yml` | Env-driven Postgres 16 database credentials/URL |
| `candidate_pack/starter/.env.example` | DB + Django + LLM vars |
| `candidate_pack/starter/.gitignore` | `.venv`, sqlite |
| `candidate_pack/starter/backend/reviews/tests/__init__.py` | Package |
| `candidate_pack/starter/backend/reviews/tests/test_models.py` | Model tests |
| `candidate_pack/starter/backend/reviews/tests/test_health.py` | Health tests |
| `PROJECT_CONTEXT.md` | This update |

**Dependencies:** Django/DRF/psycopg/dj-database-url are pinned plus Pydantic/OpenAI/HTTPX. No Celery or Redis was added. The host 3.14 environment could not build the pinned Pydantic 2.10.3 core dependency; the Docker Python 3.12 image is the intended full-dependency environment.

### Commands & results

| Command | Result |
|---|---|
| Local venv + `pip install Django==5.1.4 djangorestframework==3.15.2 dj-database-url==2.3.0` | OK (host Python 3.14 cannot install pinned `psycopg[binary]==3.2.3`; SQLite used for tests) |
| `manage.py makemigrations reviews --name initial_core_models` | OK → `0001_initial_core_models.py` |
| `manage.py makemigrations reviews --name add_review_updated_at_and_theme_name_unique` | OK → `0002_add_review_updated_at_and_theme_name_unique.py` |
| `manage.py migrate --noinput` | OK (SQLite) |
| `manage.py check` | OK — 0 issues |
| `manage.py makemigrations --check --dry-run` | **PASSED** — no model changes missing migrations |
| `manage.py test reviews.tests.test_models reviews.tests.test_health -v 2` | **PASSED — 15 tests** |
| `manage.py test reviews.tests -v 2` | **NOT FULLY RUN** — host 3.14 venv lacks Pydantic, which could not build from pinned Pydantic core 2.10.3 |
| `docker compose up` / Postgres migrate | **NOT RUN** — Docker daemon not available (`unix:///Users/admin/.colima/default/docker.sock`) |
| Full `pip install -r requirements.txt` on host 3.14 | **FAILED** — pinned native dependencies have no usable 3.14 build path here; Docker image is Python 3.12 where the pins are intended to work |

### Known issues

1. Docker/Postgres path unverified until daemon is up.
2. Host Python 3.14 ≠ Compose Python 3.12; use Compose (or a 3.12 venv) for full `requirements.txt` including psycopg.
3. Local `backend/.venv/` and `db.sqlite3` are gitignored; do not commit.
4. The classification implementation and its tests exist in the repository, but full verification is blocked locally by the Python 3.14/pinned dependency mismatch. PostgreSQL 16 startup remains unverified until Docker is available.

### Exact next task

**Classification service:** Verify the existing heuristic NONE filter, LLM provider abstraction, orchestration, and `process_jobs` worker under the Python 3.12 Docker environment, then implement `POST /api/import` and export/API wiring as the next product task.

---

## 1. Repository facts

### Layout
```
asn-clootrack/
├── PROJECT_CONTEXT.md
└── candidate_pack/
    ├── README.md
    ├── check_labels.py
    ├── data/reviews.csv
    ├── data/labels.csv
    └── starter/
        ├── docker-compose.yml
        ├── .env.example
        ├── backend/          ← models + health + tests (Prompt 3)
        └── frontend/         ← still JSX health stub
```

### Stack
| Layer | Technology |
|---|---|
| Frontend | React 18.3.1, Vite 5.4.11, JSX stub |
| Backend | Django 5.1.4, DRF 3.15.2 |
| DB | PostgreSQL 16 via Compose; SQLite fallback for local/tests |
| Ports | `${API_PORT:-8000}`, `${WEB_PORT:-3000}` |

---

## 2. Requirement checklist

| Requirement | Status |
|---|---|
| React 18 + Vite / Django 5.1 + DRF / Postgres 16 + Compose | Partial shell; models now real |
| `GET /api/health` | **Implemented + tested** |
| Core models + migrations | **Implemented + tested** |
| Env-based settings / `.env.example` | **Implemented** |
| Start without LLM API key | **Yes** (settings + health) |
| `POST /api/import` | Missing |
| Async classification + export CSV | Missing |
| Multi classification / NONE / open taxonomy (runtime) | Models ready; pipeline missing |
| Dashboard / trends | Missing |
| Import/export tests | Missing (model/health only) |

---

## 3. Architecture Decision Record (ADR) — FINAL

### ADR-001 — Scope and constraints
**Decision:** Implement inside the existing starter; do not rewrite frameworks or add Celery/Redis/Kafka.

### ADR-002 — Background processing
**Decision:** Database-backed `ProcessingJob` + Django management command worker (`process_jobs --loop`) started alongside `runserver` from the backend container CMD. The worker implementation exists in the repository and requires Docker/Python 3.12 verification.

### ADR-003 — Data model
Normalized `ProcessingJob`, `Review`, `Theme`, `SubTheme`, `ReviewClassification`.

**NONE (updated in Prompt 3):** Prefer `ReviewClassification.is_none=True` with null FKs over inserting a Theme named NONE. Export maps to `NONE,NONE,neutral`.

### ADR-004 — Classification pipeline
Heuristic NONE → batched LLM structured output → upsert Theme/SubTheme → classifications. Never read `labels.csv`. Implementation exists in `reviews/services/` and `reviews/llm/`; full tests remain blocked on the local Python/dependency mismatch.

### ADR-005 — Export contract
`202` while pending/processing; `200` CSV with exact headers when completed; error status if failed. **Not implemented yet.**

### ADR-006 — Analytics / trends
Date bounds from data; equal-duration previous window; separate negative **count** Δ vs negative **rate** Δ (pp). **Not implemented yet.**

### ADR-007 — Frontend stack
TS + Tailwind + shadcn + Lucide + Recharts + TanStack Query + react-router. **Not started.**

### ADR-008 — API design
Mandatory paths preserved; JSON product APIs as documented below.

### ADR-009 — Out of scope for v1
Celery/Redis, labels as prediction input, hardcoded theme enum, `/api/ask` unless time left.

---

## 4. Backend module structure (target vs now)

```
reviews/
  models.py              ✅
  views.py               ✅ health only
  urls.py                ✅ health route
  migrations/0001_…      ✅
  migrations/0002_…      ✅
  tests/                 ✅ model + health
  services/              🟡 present, verify under Docker
  llm/                   🟡 present, verify under Docker
  management/commands/   🟡 process_jobs present, verify under Docker
```

---

## 5. Frontend structure

Unchanged stub (`App.jsx` health poll). Target structure still as in Prompt 2.

---

## 6. API endpoints (planned shapes unchanged)

Implemented now: **`GET /api/health`** only (see Prompt 3 section).
Still planned: import, export, jobs/current, meta, overview, themes, reviews, trends — shapes as previously documented in Prompt 2.

---

## 7. Practical implementation order

| Step | Task | Status |
|---|---|---|
| **A** | Models + migration + health hardening + tests | **DONE** (Prompt 3); worker CMD still open |
| **B** | `POST /api/import` | Pending |
| **C** | Export gating + CSV | Pending |
| **D** | Classification service + `process_jobs` verification | **NEXT** |
| **E–J** | Aggregations, frontend, trends, submit | Pending |

---

## 8. Test strategy

Model + health coverage added. Still needed: import, export, NONE filter unit tests, trends math, mocked LLM orchestration.

---

## 9. Dependencies

**Pinned in `requirements.txt`:** Django 5.1.4, DRF 3.15.2, psycopg[binary] 3.2.3, dj-database-url 2.3.0, pydantic 2.10.3, openai 1.57.4, httpx 0.28.1.
No Celery or Redis dependency was added.
**Frontend libs:** still pending.

---

## 10. Risks

| Risk | Mitigation |
|---|---|
| Docker not verified this session | Re-run migrate/tests under Compose when daemon is up |
| Host Python 3.14 vs image 3.12 | Develop against Compose or 3.12 venv for psycopg |
| Classification dependencies not verified on host 3.14 | Run the full suite with Docker's Python 3.12 image |

---

## 11. Prompt / change log

| Prompt | Status | Changes |
|---|---|---|
| 1 — Inspection | COMPLETE | Created context |
| 2 — Architecture | COMPLETE | ADR + `.env.example` |
| 3 — Backend foundation | **COMPLETE** | Models, migration, settings, health, tests; see section above |

### Exact next implementation task
Verify the **classification service**: run `reviews/tests/test_classification.py` under Docker/Python 3.12, confirm the NONE filter, provider fallback, persistence, and `process_jobs` worker, then implement `POST /api/import` and export/API wiring (still no need for Celery/Redis).
