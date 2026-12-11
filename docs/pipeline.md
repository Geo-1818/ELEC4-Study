# Processing Pipeline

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

- Acquire: reads the monitoring CSV.
- Validate: required fields, ranges, dates, and coordinates; rejects bad rows.
- Clean: trims strings, normalizes dates/species, and removes duplicate IDs.
- Process: computes survival rates, status classes, and a recursive regional rollup.
- Store: writes each processed row to `processed_monitoring_records`, exports JSON/CSV, and records the pipeline run and stage logs in SQLite.
- Serve: confirms report data is available through Flask REST endpoints.

Open-Meteo weather and GBIF species lookup are separate backend integrations; neither is called by the CSV pipeline.

The in-app Pipeline page displays the same stages and the most recent run's status, records in/out, error count, and duration. Processed rows are linked to their `PipelineRun` in SQLite.
