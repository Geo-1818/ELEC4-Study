import csv
from pipeline.base import PipelineStage, StageResult
from pipeline.exceptions import PipelineError


class AcquireStage(PipelineStage):
    def __init__(self):
        super().__init__("Acquire")

    def run(self, records):
        self._start_timer()
        errors = []
        csv_path = records
        if not csv_path:
            errors.append({"row": 0, "reason": "CSV path is required"})
            return StageResult(0, 0, errors, "failed", self._stop_timer(), [])
        try:
            with open(csv_path, "r", newline="", encoding="utf-8-sig") as handle:
                data = list(csv.DictReader(handle))
        except (OSError, csv.Error) as exc:
            errors.append({"row": 0, "reason": str(exc)})
            return StageResult(0, 0, errors, "failed", self._stop_timer())
        self._log(f"acquired {len(data)} rows")
        return StageResult(len(data), len(data), errors, "done", self._stop_timer(), data)
