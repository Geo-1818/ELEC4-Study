from dataclasses import dataclass, field
from time import perf_counter
from abc import ABC, abstractmethod


@dataclass
class StageResult:
    records_in: int
    records_out: int
    errors: list = field(default_factory=list)
    status: str = "done"
    duration_ms: int = 0
    records: list = field(default_factory=list)


class PipelineStage(ABC):
    def __init__(self, name):
        self.name = name
        self.__timer = None

    def _log(self, message):
        print(f"[{self.name}] {message}")

    def _start_timer(self):
        self.__timer = perf_counter()

    def _stop_timer(self):
        elapsed = (perf_counter() - self.__timer) * 1000
        return round(elapsed, 2)

    @abstractmethod
    def run(self, records):
        raise NotImplementedError
