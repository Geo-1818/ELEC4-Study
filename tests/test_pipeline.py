import unittest
import csv
import os
import tempfile
from app import create_app
from app.extensions import db
from app.models import PipelineRun, ProcessedMonitoringRecord
from app.models import User
from config import Config
from pipeline.base import PipelineStage, StageResult
from pipeline.exceptions import PipelineError, ValidationError, DuplicateRecordError, ExternalServiceError
from pipeline.validate import ValidateStage
from pipeline.clean import CleanStage
from pipeline.process import ProcessStage
from pipeline.acquire import AcquireStage
from pipeline.store import StoreStage
from pipeline.serve import ServeStage
from pipeline.run import run_pipeline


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
        record = {
            "record_id": "1", "planted": 10, "alive": 8, "dead": 1, "missing": 1,
            "monitoring_date": "2026-01-01", "species": "Narra", "site": "Test site",
            "municipality": "Lingayen", "province": "Pangasinan", "latitude": 16.0,
            "longitude": 120.0, "survival_rate": 80.0, "status": "Good",
        }
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as temp_dir:
            try:
                os.chdir(temp_dir)
                store = StoreStage(run, "test.csv").run([record])
                self.assertEqual(store.status, "done")
                self.assertEqual(store.records_out, 1)
                stored = ProcessedMonitoringRecord.query.one()
                self.assertEqual(stored.source_record_id, "1")
                self.assertEqual(stored.survival_rate, 80.0)
                self.assertEqual(StoreStage(run, "test.csv").run([]).records_out, 0)
                with open("data/processed/monitoring.csv", encoding="utf-8") as handle:
                    self.assertIn("record_id", handle.readline())
                self.assertEqual(StoreStage(run, "test.csv").run(None).status, "failed")
                self.assertEqual(StoreStage(run, "test.csv").run([{"record_id": "invalid"}]).status, "failed")
            finally:
                os.chdir(cwd)
        serve = ServeStage().run([{"record_id": "1"}])
        self.assertEqual(serve.records_out, 1)
        serve_failure = ServeStage().run(None)
        self.assertEqual(serve_failure.status, "failed")
        self.assertEqual(ServeStage().run([]).records_out, 0)

    def test_pipeline_run_persists_processed_records_and_stage_logs(self):
        source = os.path.abspath("data/raw/sample_monitoring.csv")
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as temp_dir:
            try:
                os.chdir(temp_dir)
                result = run_pipeline(source, app=self.app)
            finally:
                os.chdir(cwd)

        self.assertEqual(result["status"], "done")
        self.assertEqual(len(result["summary"]), 6)
        run = db.session.get(PipelineRun, result["run_id"])
        self.assertEqual(len(run.stage_logs), 6)
        self.assertGreater(ProcessedMonitoringRecord.query.filter_by(run_id=run.id).count(), 0)
        admin = User(name="Pipeline Admin", username="pipeline-admin", role="admin")
        admin.set_password("Admin123!")
        db.session.add(admin)
        db.session.commit()
        client = self.app.test_client()
        login = client.post("/api/auth/login", json={"username": admin.username, "password": "Admin123!"})
        token = login.get_json()["data"]["access_token"]
        response = client.get(
            f"/api/pipeline/records?run_id={run.id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("MON-001", [item["record_id"] for item in response.get_json()["data"]])
        public_history = client.get("/api/pipeline/runs")
        self.assertEqual(public_history.status_code, 200)
        self.assertEqual(public_history.get_json()["data"][0]["id"], run.id)
        self.assertNotIn("source", public_history.get_json()["data"][0])
        self.assertEqual(client.post("/api/pipeline/run").status_code, 401)
        invalid = client.get(
            "/api/pipeline/records?run_id=bad",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(invalid.status_code, 400)
    def test_stage_result_and_polymorphism(self):
        stage = Stage("Test")
        self.assertEqual(stage.name, "Test")
        result = stage.run([1, 2])
        self.assertIsInstance(result, StageResult)
        self.assertEqual(result.records_out, 2)
        stage._start_timer()
        self.assertGreaterEqual(stage._stop_timer(), 0)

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
        duplicate = CleanStage().run([row, dict(row, record_id="1")])
        self.assertEqual(duplicate.records_out, 1)
        self.assertEqual(duplicate.errors[0]["reason"], "duplicate record_id: 1")
        self.assertEqual(CleanStage().run([]).records_out, 0)
        self.assertEqual(CleanStage().run(None).status, "failed")
        processed = ProcessStage().run([dict(row, record_id="1", monitoring_date="2026-01-01", planted="100", alive="85")])
        self.assertEqual(processed.status, "done")
        self.assertEqual(ProcessStage().run(None).status, "failed")
        boundary = ProcessStage().run([dict(row, planted="0", alive="0", dead="0", missing="0")])
        self.assertEqual(boundary.records[0]["survival_rate"], 0.0)
        self.assertEqual(ProcessStage().run([]).records_out, 0)
        self.assertEqual(
            ProcessStage()._nested_rollup({"province": {"municipality": {"site": {"planted": 10, "alive": 6}}}}),
            {"planted": 10, "alive": 6},
        )

    def test_custom_exceptions(self):
        for cls in (PipelineError, ValidationError, DuplicateRecordError, ExternalServiceError):
            with self.subTest(cls=cls):
                with self.assertRaises(cls):
                    raise cls("test")


if __name__ == "__main__":
    unittest.main()
