from datetime import date
from pipeline.base import PipelineStage, StageResult
from pipeline.exceptions import DuplicateRecordError


class CleanStage(PipelineStage):
    def __init__(self):
        super().__init__("Clean")

    def run(self, records):
        self._start_timer()
        if not isinstance(records, list):
            return StageResult(0, 0, [{"row": 0, "reason": "Clean input must be a list"}], "failed", self._stop_timer(), [])
        seen, clean, errors = set(), [], []
        for row_number, row in enumerate(records, start=2):
            record_id = str(row["record_id"]).strip()
            try:
                if record_id in seen:
                    raise DuplicateRecordError(f"duplicate record_id: {record_id}")
                seen.add(record_id)
            except DuplicateRecordError as exc:
                errors.append({"row": row_number, "reason": str(exc)})
                continue
            item = {key: (value.strip() if isinstance(value, str) else value) for key, value in row.items()}
            item["record_id"] = record_id
            item["monitoring_date"] = date.fromisoformat(item["monitoring_date"].strip()).isoformat()
            if item.get("species"):
                item["species"] = " ".join(word.capitalize() for word in item["species"].split())
            clean.append(item)
        self._log(f"cleaned {len(clean)} rows")
        return StageResult(len(records), len(clean), errors, "done", self._stop_timer(), clean)
