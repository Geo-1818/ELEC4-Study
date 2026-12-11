import csv
import json
import os
from datetime import date, datetime, timezone
from pipeline.base import PipelineStage, StageResult
from app.extensions import db
from app.models import ProcessedMonitoringRecord


class StoreStage(PipelineStage):
    def __init__(self, run, source):
        super().__init__("Store")
        self.pipeline_run = run
        self.source = source

    def run(self, records):
        self._start_timer()
        if not isinstance(records, list):
            return StageResult(0, 0, [{"row": 0, "reason": "Store input must be a list"}], "failed", self._stop_timer(), [])
        stored_records = []
        for row_number, record in enumerate(records, start=2):
            try:
                stored_records.append(ProcessedMonitoringRecord(
                    run_id=self.pipeline_run.id,
                    source_record_id=str(record["record_id"]).strip(),
                    planted=int(record["planted"]),
                    alive=int(record["alive"]),
                    dead=int(record["dead"]),
                    missing=int(record["missing"]),
                    monitoring_date=date.fromisoformat(str(record["monitoring_date"]).strip()),
                    species=record.get("species"),
                    site=record.get("site"),
                    municipality=record.get("municipality"),
                    province=record.get("province"),
                    latitude=float(record["latitude"]) if record.get("latitude") not in (None, "") else None,
                    longitude=float(record["longitude"]) if record.get("longitude") not in (None, "") else None,
                    survival_rate=float(record["survival_rate"]),
                    status=str(record["status"]),
                ))
            except (KeyError, TypeError, ValueError) as exc:
                return StageResult(
                    len(records),
                    0,
                    [{"row": row_number, "reason": f"Invalid processed record: {exc}"}],
                    "failed",
                    self._stop_timer(),
                    [],
                )
        os.makedirs("data/processed", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        processed_json = "data/processed/monitoring.json"
        processed_csv = "data/processed/monitoring.csv"
        with open(processed_json, "w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2)
        with open(processed_csv, "w", newline="", encoding="utf-8") as handle:
            fieldnames = list(records[0].keys()) if records else [
                "record_id", "planted", "alive", "dead", "missing", "monitoring_date",
                "species", "site", "municipality", "province", "latitude", "longitude",
                "survival_rate", "status",
            ]
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
        db.session.add_all(stored_records)
        self.pipeline_run.completed_at = datetime.now(timezone.utc)
        self.pipeline_run.status = "done"
        db.session.commit()
        self._log(f"stored {len(stored_records)} rows")
        return StageResult(len(records), len(stored_records), [], "done", self._stop_timer(), records)
