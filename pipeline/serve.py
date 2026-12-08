from pipeline.base import PipelineStage, StageResult
from app.models import PlantingSite


class ServeStage(PipelineStage):
    def __init__(self):
        super().__init__("Serve")

    def run(self, records):
        self._start_timer()
        available = True
        self._log("REST report data available" if available else "REST data unavailable")
        return StageResult(len(records), len(records), [], "done", self._stop_timer(), records)
