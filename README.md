# CS-26: Tree Planting Program Monitoring and Survival Rate Report

**One-line description:** A Flask dashboard for monitoring planted seedlings, survival rates, weather, and CSV pipeline reports.

**Live URL:** https://elec4-study.onrender.com

## 2. Problem, objectives, users

The project replaces scattered planting records with one searchable system. Objectives are to record sites, activities, seedlings, and monitoring surveys; calculate survival rates; generate reports; and run a reproducible CSV pipeline. Primary users are administrators and members.

## 3. Features with screenshots

- Dashboard, planting site, activity, species, seedling, and monitoring CRUD
- Leaflet site map and analytics reports
- Admin user management
- CSV processing pipeline with stage logs and rejected-row report
- Open-Meteo weather and GBIF species lookup
- System architecture and AI-slop comparison pages

Screenshots:

- [Dashboard - after desktop](app/static/img/compare/after-desktop.png)
- [Mobile dashboard - after](app/static/img/compare/after-mobile.png)
- [Before monitoring workflow](app/static/img/compare/before-feature-workflow.png)
- [After monitoring workflow](app/static/img/compare/after-feature-workflow.png)

## 4. Tech stack

- Python 3.13+
- Flask 3, Flask-SQLAlchemy, Flask-JWT-Extended
- SQLite
- `requests`, `python-dotenv`, `gunicorn`
- HTML, CSS, JavaScript, Leaflet, Mermaid
- `unittest`
- GitHub and Gunicorn-compatible hosting
- Additional installed runtime modules: `blinker`, `certifi`, `charset-normalizer`, `click`, `idna`, `itsdangerous`, `Jinja2`, `MarkupSafe`, `PyJWT`, `SQLAlchemy`, `urllib3`, and `Werkzeug`.

## 5. System architecture

See [system architecture](docs/architecture.html). The browser uses Flask templates and JavaScript, calls REST blueprints, stores records in SQLite, and optionally calls Open-Meteo and GBIF.

```mermaid
flowchart LR
  U[Users] --> F[Frontend]
  F --> B[Flask Backend]
  B --> D[(SQLite)]
  B --> P[Pipeline]
  B --> E[Open-Meteo / GBIF]
```

## 6. Pipeline

See [pipeline documentation](docs/pipeline.md).

```mermaid
flowchart LR
  A[Acquire: monitoring CSV] --> B[Validate]
  B -->|valid rows| C[Clean and deduplicate]
  B -->|invalid rows| X[Rejected rows and run log]
  C --> D[Process: survival rate and classification]
  D --> E[(SQLite: processed records and stage logs)]
  E --> F[REST API and reports]
  F --> G[Pipeline page and dashboard]
```

Stages: Acquire (CSV), Validate (required fields/ranges/dates), Clean (trim/normalize/deduplicate), Process (survival rates/classifications/rollups), Store (SQLite processed records plus JSON/CSV files and run logs), Serve (REST API availability). Open-Meteo and GBIF are separate backend integrations, not pipeline inputs.

## 7. Course topics map

See [COURSE_TOPICS_MAP.md](COURSE_TOPICS_MAP.md) for file and function examples.

## 8. RESTful API endpoint table

| Method | Path | Description | Request body | Sample response | Role |
|---|---|---|---|---|---|
| POST | `/api/auth/login` | Authenticate | `{username,password}` | `{data:{access_token,user}}` | Public |
| GET | `/api/health` | Health check | None | `{status:"ok"}` | Public |
| GET | `/api/sites`, `/api/activities`, `/api/species`, `/api/seedlings` | List core records | Optional `page`, `per_page` for core CRUD lists | `{data:[...]}` | Authenticated |
| GET | `/api/monitoring` | List monitoring records | Optional `page`, `per_page` | `{data:[...]}` | Administrator |
| GET | `/api/sites/<id>`, `/api/activities/<id>`, `/api/species/<id>`, `/api/seedlings/<id>` | Get one core record | None | `{data:{...}}` | Authenticated |
| GET | `/api/monitoring/<id>` | Get one monitoring record | None | `{data:{...}}` | Administrator |
| POST | `/api/sites`, `/api/activities`, `/api/species`, `/api/seedlings` | Create core record | Resource-specific JSON fields | `{data:{...}}`, 201 | Authenticated |
| POST | `/api/monitoring` | Create monitoring record | Monitoring-specific JSON fields | `{data:{...}}`, 201 | Administrator |
| PUT | `/api/sites/<id>`, `/api/activities/<id>`, `/api/species/<id>`, `/api/seedlings/<id>` | Update core record | Resource-specific JSON fields | `{data:{...}}`, 200 | Authenticated |
| PUT | `/api/monitoring/<id>` | Update monitoring record | Monitoring-specific JSON fields | `{data:{...}}`, 200 | Administrator |
| DELETE | `/api/sites/<id>`, `/api/activities/<id>`, `/api/species/<id>`, `/api/seedlings/<id>` | Delete core record | None | Empty body, 204 | Authenticated |
| DELETE | `/api/monitoring/<id>` | Delete monitoring record | None | Empty body, 204 | Administrator |
| POST | `/api/auth/register` | Register a member account | `{name,username,password}` | `{data:{access_token,user}}`, 201 | Public |
| GET | `/api/reports/dashboard` | Aggregate dashboard report | None | `{data:{...}}` | Authenticated |
| POST | `/api/pipeline/run` | Run pipeline or upload CSV | multipart `file` | `{data:{run_id,status,summary}}` | Admin |
| GET | `/api/pipeline/runs` | Latest 20 pipeline runs with stage summaries | None | `{data:[{id,status,stages,...}]}` | Public (read-only) |
| GET | `/api/pipeline/runs/latest` | Latest run with rejected-row details | None | `{data:{stages,rejected}}` | Authenticated |
| GET | `/api/pipeline/records?run_id=<id>` | List up to 100 stored processed rows; optionally filter by run | None | `{data:[{record_id, survival_rate, status, ...}]}` | Authenticated |
| GET | `/api/sites/<id>/weather` | Historical weather | Query `start,end` | `{data:{total_rain_mm,...}}` | Authenticated |
| GET | `/api/species/lookup?name=Narra` | Species scientific-name lookup | Query `name` | `{data:{name,match}}` | Authenticated |
| CRUD | `/api/users` | Manage accounts | JSON fields | `{data:{...}}` | Admin |

## 9. External APIs table

| API | Link | Purpose | Key |
|---|---|---|---|
| Open-Meteo | https://open-meteo.com/ | Historical rainfall and temperature | No |
| GBIF Species Match | https://api.gbif.org/v1/species/match | Match common names to scientific names | No |
| PSGC Cloud | https://psgc.cloud/ | Current Philippine province and city/municipality options for planting sites (based on PSA PSGC) | No |

## 10. Installation and run

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip list
python -m unittest discover -s tests -v
python -m pipeline.run
flask --app run.py run
```

## 11. Environment variables

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask secret; required in production |
| `JWT_SECRET_KEY` | JWT signing secret; required in production |
| `FLASK_ENV` | Set `production` on hosted deployments |
| `DATABASE_URL` | Optional SQLAlchemy database URL |
| `PORT` | Local server port |
| `AUTO_SEED` | Set `true` to seed an empty users table at startup |
| `SEED_ADMIN_PASSWORD` | Development admin seed password |
| `SEED_MEMBER_PASSWORD` | Development member seed password |

No secrets are committed. Copy `.env.example` to `.env`.

## 12. Database and sample data

SQLite tables include users, planting sites, tree species, planting activities, seedling records, monitoring records, processed monitoring records, pipeline runs, and pipeline stage logs. Each pipeline run stores its successfully processed rows in `processed_monitoring_records`, linked to that run.

```powershell
python -m scripts.seed
```

- 20 seed users per role
- 20 planting sites
- 20 tree species
- 20 realistic, fictional demonstration planting activities, clearly marked in their notes
- 20 seedling records
- 20 monitoring records
- Test accounts: `admin` / `Admin123!`, `member` / `Member123!`

## 13. Testing

The suite uses `unittest.TestCase`, in-memory SQLite, Flask test clients, mocks for external APIs, pipeline stages, validation, seed counts, and frontend routes.

```powershell
python -m unittest discover -s tests -v 2> docs/test-results.txt
```

The verbose result is recorded in [docs/test-results.txt](docs/test-results.txt). Capture and add a terminal screenshot of the passing run before the presentation; that image is not yet in the repository.

## 14. Deployment

Use `Procfile` with `gunicorn run:app`. Set all production secrets, `FLASK_ENV=production`, `AUTO_SEED=true`, and a persistent database URL if available. SQLite on free ephemeral hosts can be reset; use persistent storage or a managed database for production. Free-tier limits can include sleep, storage loss, and external API quota limits.

Live verification: the `/api/health` route currently returns HTTP 200, while automated verification of `/login` received HTTP 503. Live login, CRUD, pipeline, and authenticated testing remain manual-action required until the Render service is redeployed or restarted and credentials are provided.

## 15. AI slop vs. engineered comparison

The deliberately naive monitoring example is isolated in [ai_slop/monitoring_naive.py](ai_slop/monitoring_naive.py). It is never registered or deployed. `/compare` displays actual before/after desktop, mobile, and feature screenshots plus the ten-category and test comparison.

## 16. AI usage disclosure

AI tools assisted with implementation and test drafting. All project behavior was reviewed and should be explained by team members. External API requests do not send API keys because the selected services do not require one.

## 17. Contributors table

| Name | GitHub username | Role |
|---|---|---|
| HEART CABREZA LAROYA | `23ln5400ms-cmd` | Frontend, UI/UX, responsive design, frontend testing, documentation |
| ESTIFANIE FERNANDO | `httpaniii` | Frontend participation, UI/UX contribution, and project contributor record |
| IAN GEOFREY SANGALANG | `Geo-1818` | Led most backend development, including API, database, pipeline, integrations, and deployment |

### Estifanie Fernando's contributions

- Participated in the frontend user interface and overall visual direction.
- Contributed to the glassmorphism UI implementation across dashboard panels, cards, forms, navigation, dialogs, and responsive layouts.
- Participated in documenting and presenting team contributors within the application and README.
- GitHub username: `httpaniii`.
