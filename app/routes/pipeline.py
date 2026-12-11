import os
import json
from flask import Blueprint, request
from flask_jwt_extended import get_jwt, jwt_required
from app.models import PipelineRun, ProcessedMonitoringRecord
from app.utils.responses import error, success
from pipeline.run import run_pipeline

pipeline_bp = Blueprint("pipeline", __name__, url_prefix="/api/pipeline")


def admin_only():
    if get_jwt().get("role") != "admin":
        return error("Administrator access required", 403)
    return None


@pipeline_bp.post("/run")
@jwt_required()
def run():
    denied = admin_only()
    if denied:
        return denied
    uploaded = request.files.get("file")
    path = "data/raw/sample_monitoring.csv"
    if uploaded:
        os.makedirs("data/uploads", exist_ok=True)
        path = os.path.join("data/uploads", uploaded.filename or "upload.csv")
        uploaded.save(path)
    result = run_pipeline(path)
    return success(result, 201 if result["status"] == "done" else 200)


@pipeline_bp.get("/runs")
@jwt_required()
def runs():
    rows = PipelineRun.query.order_by(PipelineRun.started_at.desc()).limit(20).all()
    return success([{
        "id": row.id,
        "started_at": row.started_at.isoformat() if row.started_at else None,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
        "status": row.status,
        "source": row.source,
        "rejected_count": row.rejected_count,
        "stages": [{
            "stage_name": stage.stage_name,
            "status": stage.status,
            "records_in": stage.records_in,
            "records_out": stage.records_out,
            "error_count": stage.error_count,
            "duration_ms": stage.duration_ms,
        } for stage in row.stage_logs],
    } for row in rows])


@pipeline_bp.get("/records")
@jwt_required()
def processed_records():
    query = ProcessedMonitoringRecord.query.order_by(ProcessedMonitoringRecord.id.desc())
    run_id = request.args.get("run_id")
    if run_id is not None:
        try:
            run_id = int(run_id)
            if run_id < 1:
                raise ValueError
        except ValueError:
            return error("run_id must be a positive integer", 400)
        query = query.filter_by(run_id=run_id)
    return success([record.to_dict() for record in query.limit(100).all()])


@pipeline_bp.get("/runs/latest")
@jwt_required()
def latest():
    row = PipelineRun.query.order_by(PipelineRun.started_at.desc()).first()
    if not row:
        return success({"stages": [], "rejected": []})
    rejected = json.loads(row.rejected_json) if row.rejected_json else []
    return success({
        "id": row.id,
        "started_at": row.started_at.isoformat() if row.started_at else None,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
        "status": row.status,
        "source": row.source,
        "rejected_count": row.rejected_count,
        "stages": [{
            "stage_name": stage.stage_name,
            "status": stage.status,
            "records_in": stage.records_in,
            "records_out": stage.records_out,
            "error_count": stage.error_count,
            "duration_ms": stage.duration_ms,
        } for stage in row.stage_logs],
        "rejected": rejected,
    })
