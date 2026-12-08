import csv
import json
import os
from datetime import datetime, timezone

from app import create_app
from app.extensions import db
from app.models import PipelineRun, PipelineStageLog
from pipeline.acquire import AcquireStage
from pipeline.validate import ValidateStage
from pipeline.clean import CleanStage
from pipeline.process import ProcessStage
from pipeline.store import StoreStage
from pipeline.serve import ServeStage


def run_pipeline(csv_path=None, app=None):
    app = app or create_app()
    csv_path = csv_path or "data/raw/sample_monitoring.csv"
    with app.app_context():
        db.create_all()
        run = PipelineRun(source=csv_path, started_at=datetime.now(timezone.utc), status="running")
        db.session.add(run)
        db.session.commit()

        stages = [AcquireStage(), ValidateStage(), CleanStage(), ProcessStage(), StoreStage(run, csv_path), ServeStage()]
        records = csv_path
        summary = []
        rejected = []
        failed = False
        for stage in stages:
            if stage.name == "Acquire":
                acquire = stage.run(records)
                records = acquire.records if acquire.records else []
                result = acquire
            else:
                result = stage.run(records)
                if result.records:
                    records = result.records
            if stage.name == "Store":
                result = stage.run(records)
            summary.append({
                "stage": stage.name,
                "status": getattr(locals().get("result"), "status", "done"),
                "records_in": result.records_in,
                "records_out": result.records_out,
                "error_count": len(result.errors),
                "duration_ms": result.duration_ms,
            })
            rejected.extend(result.errors)
            db.session.add(PipelineStageLog(
                run_id=run.id,
                stage_name=stage.name,
                status=result.status,
                records_in=result.records_in,
                records_out=result.records_out,
                error_count=len(result.errors),
                duration_ms=result.duration_ms,
            ))
            db.session.commit()
            if result.status == "failed":
                failed = True
                run.status = "failed"
                run.rejected_count = len(rejected)
                run.rejected_json = json.dumps(rejected)
                db.session.commit()
                break
        if not failed:
            run.status = "done"
            run.rejected_count = len(rejected)
            run.rejected_json = json.dumps(rejected)
            db.session.commit()

        os.makedirs("logs", exist_ok=True)
        with open("logs/pipeline.log", "a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now(timezone.utc).isoformat()} run={run.id} status={run.status} rejected={len(rejected)}\n")

        print("Pipeline summary")
        print(f"{'Stage':12} {'Status':8} {'In':>5} {'Out':>5} {'Errors':>7} {'ms':>10}")
        for item in summary:
            print(f"{item['stage']:12} {item['status']:8} {item['records_in']:>5} {item['records_out']:>5} {item['error_count']:>7} {item['duration_ms']:>10}")
        return {"run_id": run.id, "status": run.status, "summary": summary, "rejected": rejected}


def load_rows(csv_path):
    with open(csv_path, "r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    run_pipeline()
