# Ian Module Documentation

## Responsibility

The Ian backend provides authentication, SQLite persistence, CRUD APIs, survival monitoring, reports, and backend validation for the shared CS-26 application.

## Database tables

- `users`: accounts and roles
- `planting_sites`: geographic planting locations
- `planting_activities`: planting events associated with one site
- `tree_species`: species master data
- `seedling_records`: quantity planted for one species in one activity
- `monitoring_records`: alive, dead, and missing counts on a monitoring date

Relationships:

- A planting site has many planting activities.
- A user creates planting activities.
- A planting activity has many seedling records.
- A tree species has many seedling records.
- A seedling record has many monitoring records.

## Authentication

Send `POST /api/auth/login` with:

```json
{"username":"admin","password":"Admin123!"}
```

The response includes `data.access_token`. Send it as:

`Authorization: Bearer <access_token>`

Protected endpoints require authentication. User-management endpoints require the `admin` role.

## Core endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Current user |
| GET/POST | `/api/users` | List/create users |
| GET/PUT/DELETE | `/api/users/{id}` | Manage a user |
| GET/POST | `/api/sites` | Manage planting sites |
| GET/PUT/DELETE | `/api/sites/{id}` | Manage a planting site |
| GET/POST | `/api/activities` | Manage planting activities |
| GET/PUT/DELETE | `/api/activities/{id}` | Manage a planting activity |
| GET/POST | `/api/species` | Manage tree species |
| GET/PUT/DELETE | `/api/species/{id}` | Manage species |
| GET/POST | `/api/seedlings` | Manage seedling/planting records |
| GET/PUT/DELETE | `/api/seedlings/{id}` | Manage a seedling record |
| GET/POST | `/api/monitoring` | Manage monitoring history |
| GET/PUT/DELETE | `/api/monitoring/{id}` | Manage a monitoring record |
| GET | `/api/reports/dashboard` | Dashboard totals |
| GET | `/api/reports/survival-by-site` | Survival grouped by site |
| GET | `/api/reports/survival-by-species` | Survival grouped by species |

## JSON examples

Planting site:

```json
{
  "name": "Lingayen Coastal Reforestation Area",
  "municipality": "Lingayen",
  "province": "Pangasinan",
  "latitude": 16.0218,
  "longitude": 120.2319,
  "area_hectares": 2.5
}
```

Seedling record:

```json
{"activity_id": 1, "species_id": 1, "quantity_planted": 100}
```

Monitoring record:

```json
{
  "seedling_record_id": 1,
  "monitoring_date": "2026-09-15",
  "alive_count": 92,
  "dead_count": 6,
  "missing_count": 2,
  "notes": "Three-month monitoring"
}
```

## Survival calculation

```text
Survival Rate = (alive_count / quantity_planted) * 100
```

The result is rounded to two decimal places. Zero planted seedlings return `0.0`. Counts must be non-negative integers, and alive plus dead plus missing cannot exceed the quantity planted.

## Error format

```json
{"error":{"message":"A valid JSON object is required"}}
```

Validation errors normally use HTTP 422, missing resources use 404, conflicts use 409, and unauthorized/forbidden operations use 401/403.

## Known dependencies

Heart's frontend should use the exact endpoint and field names above. Map and frontend analytics remain unimplemented in the Ian module. The database seed is development-only demonstration data.
