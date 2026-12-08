import csv
import json
import os
from datetime import datetime, timezone
from pipeline.base import PipelineStage, StageResult
from app.extensions import db
from app.models import PipelineRun, PipelineStageLog


class StoreStage(PipelineStage):
    def __init__(self, run, source):
        super().__init__("Store")
        self.pipeline_run = run
        self.source = source

    def run(self, records):
        self._start_timer()
        if records is None:
            return StageResult(0, 0, [{"row": 0, "reason": "No processed records"}], "failed", self._stop_timer(), [])
        os.makedirs("data/processed", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        processed_json = "data/processed/monitoring.json"
        processed_csv = "data/processed/monitoring.csv"
        with open(processed_json, "w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2)
        if records:
            with open(processed_csv, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(records[0].keys()))
                writer.writeheader()
                writer.writerows(records)
        self.pipeline_run.completed_at = datetime.now(timezone.utc)
        self.pipeline_run.status = "done"
        db.session.commit()
        self._log(f"stored {len(records)} rows")
        return StageResult(len(records), len(records), [], "done", self._stop_timer(), records)
