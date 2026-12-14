# ELEC4 Requirements Compliance Report

## Status Summary

| Area | Status |
|---|---|
| Database seeding | COMPLETE |
| Processing pipeline | COMPLETE locally; processed rows now persist in SQLite |
| API audit | COMPLETE |
| Test suites | COMPLETE locally; 31 unittest tests and 32 pytest tests pass |
| External API handling | COMPLETE |
| AI slop comparison | COMPLETE |
| Architecture page | PARTIAL: local architecture documented; deployment status is not healthy |
| Deployment configuration | PARTIAL |
| README and test evidence | PARTIAL: test log updated; required test-output screenshot still needs capture |
| Git branches and README contributors | PARTIAL; contributor list was edited in the worktree and needs team confirmation |

## Seed Data

- `python -m scripts.seed` creates or supplements all core records.
- `python -m scripts.seed --verify` prints table counts.
- Local verified counts: 20 admin users, 20 member users, 20 planting sites, 20 tree species, 20 planting activities, 20 seedling records, and 20 monitoring records.
- Seeding is idempotent and never drops existing records during normal or startup execution.

## Pipeline

- Acquire, Validate, Clean, Process, Store, and Serve execute once in order.
- StoreStage is executed exactly once.
- Last run: 30 acquired, 27 validated, 27 cleaned, 27 processed, 27 stored, 27 served.
- Three deliberately invalid sample rows were rejected.
- Processed rows are stored in `ProcessedMonitoringRecord` and linked to the `PipelineRun`.
- Complete stage counters and duration values are stored in `PipelineRun` and `PipelineStageLog`.
- The existing in-app Pipeline page shows the most recent per-stage status, records in/out, errors, and duration.

## API

Verified locally:

- Health and login routes return HTTP 200.
- Registration returns 201 and duplicate username returns 409.
- Unauthorized requests return 401.
- Missing records return 404.
- Forbidden role access returns 403.
- DELETE operations return 204.
- Stored pipeline output is available as authenticated JSON at `/api/pipeline/records`, with optional `run_id` filtering and a bounded response.
- Consistent `{ "error": { "message": ... } }` JSON errors are used.

## Tests

Latest local validation (2026-12-15):

```text
python -m pytest
32 passed in 10.14s

python -m unittest discover -s tests -v
Ran 31 tests in 9.112s
OK
```

The unittest runner emits `ResourceWarning`s for unclosed static-file/database handles; they do not fail the suite. The slop-comparison runner also passes: naive 0 failures/errors; engineered 0 failures/errors.
The required test-output screenshot has not been captured.

Actual test log: [docs/test-results.txt](docs/test-results.txt).

Latest comparison command: `python -m tests.slop_comparison.run_comparison`.

## Database

- SQLite initialization and pipeline processed-row persistence are verified.
- CRUD insertion, update, deletion, foreign keys, and seed counts are tested.
- In-memory SQLite test isolation is used.

## External APIs

- Open-Meteo and GBIF calls are made from backend services.
- Five-second request timeouts are configured.
- Success, timeout, connection failure, HTTP status, invalid JSON, rate limit, and caching paths are covered by mocked tests.
- Live Render verification could not complete during an HTTP 503 outage.

## AI Slop Comparison

- Separate naive implementation: [ai_slop/monitoring_naive.py](ai_slop/monitoring_naive.py).
- Naive HTML evidence: [ai_slop/monitoring_naive.html](ai_slop/monitoring_naive.html).
- Actual desktop/mobile/feature screenshots are stored in [app/static/img/compare/](app/static/img/compare/).
- `/compare` includes desktop, mobile, feature, ten-category, and test comparisons.

## Architecture

- [docs/architecture.html](docs/architecture.html) documents the real frontend, backend, SQLite tables, external APIs, Render configuration, pipeline, runtime flows, status legend, and unavailable items.
- Light and dark modes follow `prefers-color-scheme`.
- Desktop, tablet, and mobile CSS layouts are included.

## Deployment

- [Procfile](Procfile) uses `gunicorn run:app`.
- [render.yaml](render.yaml) declares Python hosting, build command, start command, and secret variables.
- Render live URL: https://elec4-study.onrender.com
- Last recorded deployment verification: `/api/health` returned HTTP 200. `/login` returned HTTP 503 during Playwright verification; the deployment must be checked again after redeploying.

## Git and Contributors

- Existing branches were preserved.
- `main` and `feature/heart-frontend` exist.
- No commits or branches are pushed; credentials and approval are not available.
- Pull requests cannot be created without repository credentials.
- [README.md](README.md) contains both named contributors. Heart's GitHub username requires manual entry.

## README

- The README preserves the required 17-section order.
- It includes live URL, architecture, Mermaid pipeline, API table, external APIs, environment variables, sample counts, tests, deployment, AI comparison, AI disclosure, and contributors.

## Manual Actions Required

1. Restart or redeploy the Render service and verify that HTTPS login and the main workflow return successfully; the latest recorded `/login` check was HTTP 503.
2. Set production `SECRET_KEY`, `JWT_SECRET_KEY`, `AUTO_SEED=true`, and a persistent database configuration on Render.
3. Add Heart Cabreza Laroya's exact GitHub username.
4. Create or open feature branches and pull requests using GitHub credentials.
5. Perform final live login, registration, CRUD, pipeline, reports, weather, GBIF, and mobile smoke testing.
6. Replace or augment local screenshots with deployed-production screenshots if the instructor requires them to show the live host.
7. Capture and add a screenshot of passing test output (pytest or unittest).
