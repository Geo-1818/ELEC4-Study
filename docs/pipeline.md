# Processing Pipeline

```mermaid
flowchart LR
  A[Acquire: CSV + external API] --> B[Validate]
  B -->|valid| C[Clean]
  B -->|invalid| X[Error log]
  C --> D[Process: survival rate]
  D --> E[(SQLite)]
  E --> F[REST API /api]
  F --> G[Dashboard charts]
```

- Acquire: reads CSV and optionally external service data.
- Validate: required fields, ranges, dates, and coordinates; rejects bad rows.
- Clean: trims strings, normalizes dates/species, and removes duplicate IDs.
- Process: computes survival rates, status classes, and a recursive regional rollup.
- Store: writes JSON/CSV and pipeline run/stage database logs.
- Serve: confirms report data is available through Flask REST endpoints.
