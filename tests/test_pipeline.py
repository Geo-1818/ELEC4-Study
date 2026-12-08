import unittest
import csv
import os
import tempfile
from app import create_app
from app.extensions import db
from app.models import PipelineRun
from config import Config
from pipeline.base import PipelineStage, StageResult
from pipeline.exceptions import PipelineError, ValidationError, DuplicateRecordError, ExternalServiceError
from pipeline.validate import ValidateStage
from pipeline.clean import CleanStage
from pipeline.process import ProcessStage
from pipeline.acquire import AcquireStage
from pipeline.store import StoreStage
from pipeline.serve import ServeStage


class Stage( PipelineStage):
    def run(self, records):
        return StageResult(len(records), len(records), [], "done", 1)


class PipelineTestCase(unittest.TestCase):
    def setUp(self):
        class PipelineTestConfig(Config):
            TESTING = True
            SQLALCHEMY_DATABASE_URI = "sqlite://"
            SECRET_KEY = "pipeline-secret-key-with-at-least-32-characters"
            JWT_SECRET_KEY = "pipeline-jwt-key-with-at-least-32-characters"
        self.app = create_app(PipelineTestConfig)
        self.app.app_context().push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()

    def test_acquire_positive_negative_boundary(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["record_id"])
            writer.writeheader()
            writer.writerow({"record_id": "1"})
            path = handle.name
        try:
            positive = AcquireStage().run(path)
            self.assertEqual(positive.records_out, 1)
        finally:
            os.unlink(path)
        self.assertEqual(AcquireStage().run("missing.csv").status, "failed")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="", encoding="utf-8") as handle:
            handle.write("record_id\n")
            empty_path = handle.name
        try:
            boundary = AcquireStage().run(empty_path)
            self.assertEqual(boundary.records_out, 0)
        finally:
            os.unlink(empty_path)

    def test_store_and_serve(self):
        run = PipelineRun(source="test.csv", status="running")
        db.session.add(run)
        db.session.commit()
        store = StoreStage(run, "test.csv").run([{"record_id": "1"}])
        self.assertEqual(store.status, "done")
        store_failure = StoreStage(run, "test.csv").run(None)
        self.assertEqual(store_failure.status, "failed")
        serve = ServeStage().run([{"record_id": "1"}])
        self.assertEqual(serve.records_out, 1)
        serve_failure = ServeStage().run(None)
        self.assertEqual(serve_failure.status, "failed")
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
