# Heart Frontend Module Documentation

## Responsibility

Heart owns the shared application's presentation layer: login and logout, responsive navigation, dashboard, CRUD interfaces, survival history, analytics, printable reports, and the optional coordinate-based site map.

## Implementation

- Flask serves the login and application templates.
- Vanilla JavaScript calls the existing `/api` endpoints with the JWT returned by login.
- The access token and current user are kept in browser local storage. Logout removes both values.
- CSS provides desktop, tablet, mobile, and print layouts.
- Leaflet renders planting sites when the backend provides latitude and longitude. An unavailable map library or missing coordinates produces a usable fallback instead of fake map data.

## Pages

| Route | Interface |
|---|---|
| `/login` | Login form and API validation feedback |
| `/dashboard` | Backend dashboard totals and charts |
| `/sites` | Planting-site CRUD |
| `/activities` | Planting-activity CRUD |
| `/species` | Tree-species CRUD |
| `/seedlings` | Seedling planting-record CRUD |
| `/monitoring` | Monitoring record CRUD and history |
| `/analytics` | Backend survival reports, monitoring trend, and print view |
| `/map` | Coordinate markers from planting-site records |
| `/users` | Administrator-only account management |

## API contract usage

The frontend uses the endpoint names and JSON fields documented in `IAN_MODULE_DOCUMENTATION.md`. It does not define separate database models or substitute invented values. API errors are displayed in the interface, and network failures show a retry state.

## Known integration dependencies

- The backend must be running for login and data operations.
- User-management controls require an administrator role.
- Monitoring forms require existing seedling records.
- Analytics trends use existing monitoring records; there is no separate trend endpoint.
- Map tiles require network access. Coordinate display and site details depend on real `latitude` and `longitude` values.

## Frontend testing

Run:

```powershell
python -m pytest tests -q
```

The test suite verifies health/login, frontend routes, static assets, and backend CRUD behavior. Browser workflows can be exercised with an account from the seeded database.
