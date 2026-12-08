import unittest
from pipeline.base import PipelineStage, StageResult
from pipeline.exceptions import PipelineError, ValidationError, DuplicateRecordError, ExternalServiceError
from pipeline.validate import ValidateStage
from pipeline.clean import CleanStage
from pipeline.process import ProcessStage


class Stage( PipelineStage):
    def run(self, records):
        return StageResult(len(records), len(records), [], "done", 1)


class PipelineTestCase(unittest.TestCase):
    def test_stage_result_and_polymorphism(self):
        stage = Stage("Test")
        result = stage.run([1, 2])
        self.assertIsInstance(result, StageResult)
        self.assertEqual(result.records_out, 2)

    def test_validate_positive_negative_boundary(self):
        base = {"record_id": "1", "planted": "100", "alive": "85", "dead": "10", "missing": "5", "monitoring_date": "2026-01-01"}
        positive = ValidateStage().run([base])
        self.assertEqual(positive.records_out, 1)
        negative = dict(base, planted="-1")
        self.assertEqual(ValidateStage().run([negative]).records_out, 0)
        boundary = dict(base, alive="100", dead="0", missing="0")
        self.assertEqual(ValidateStage().run([boundary]).records_out, 1)

    def test_clean_and_process(self):
        row = {"record_id": " 1 ", "planted": "100", "alive": "85", "dead": "10", "missing": "5", "monitoring_date": "2026-01-01", "species": " narra "}
        clean = CleanStage().run([row])
        self.assertEqual(clean.records_out, 1)
        processed = ProcessStage().run([dict(row, record_id="1", monitoring_date="2026-01-01", planted="100", alive="85")])
        self.assertEqual(processed.status, "done")

    def test_custom_exceptions(self):
        for cls in (PipelineError, ValidationError, DuplicateRecordError, ExternalServiceError):
            with self.subTest(cls=cls):
                with self.assertRaises(cls):
                    raise cls("test")


if __name__ == "__main__":
    unittest.main()
