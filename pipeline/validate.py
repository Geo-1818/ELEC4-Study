from datetime import date
from pipeline.base import PipelineStage, StageResult
from pipeline.exceptions import ValidationError


class ValidateStage(PipelineStage):
    def __init__(self):
        super().__init__("Validate")

    def run(self, records):
        self._start_timer()
        valid, errors = [], []
        for row_number, row in enumerate(records, start=2):
            try:
                required = ("record_id", "planted", "alive", "dead", "missing", "monitoring_date")
                if any(not str(row.get(field, "")).strip() for field in required):
                    raise ValidationError("missing required value")
                record_id = str(row["record_id"]).strip()
                planted, alive, dead, missing = (int(row[name]) for name in ("planted", "alive", "dead", "missing"))
                if planted < 0 or alive < 0 or dead < 0 or missing < 0:
                    raise ValidationError("counts must be non-negative")
                if alive + dead + missing > planted:
                    raise ValidationError("alive + dead + missing exceeds planted")
                date.fromisoformat(row["monitoring_date"].strip())
                if row.get("latitude"):
                    lat = float(row["latitude"])
                    if lat < -90 or lat > 90:
                        raise ValidationError("latitude out of range")
                if row.get("longitude"):
                    lng = float(row["longitude"])
                    if lng < -180 or lng > 180:
                        raise ValidationError("longitude out of range")
            except (ValidationError, ValueError, KeyError) as exc:
                errors.append({"row": row_number, "reason": str(exc)})
                continue
            else:
                valid.append(row)
            finally:
                pass
        self._log(f"validated {len(valid)} rows; rejected {len(errors)}")
        return StageResult(len(records), len(valid), errors, "done", self._stop_timer(), valid)
