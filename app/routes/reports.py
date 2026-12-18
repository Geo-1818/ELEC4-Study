from flask import Blueprint, request
from flask_jwt_extended import get_jwt, jwt_required
from sqlalchemy import func

from app.extensions import db
from app.models import MonitoringRecord, PlantingActivity, PlantingSite, SeedlingRecord, TreeSpecies
from app.services.survival_service import calculate_survival_rate
from app.utils.responses import error, success

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


def admin_required():
    if get_jwt().get("role") != "admin":
        return error("Administrator access required", 403)
    return None


def municipality_filter(query, municipality):
    if municipality:
        return query.filter(func.lower(PlantingSite.municipality) == municipality.lower())
    return query


@reports_bp.get("/dashboard")
@jwt_required()
def dashboard():
    municipality = request.args.get("municipality", "").strip()
    seedling_query = (
        db.session.query(SeedlingRecord)
        .join(PlantingActivity)
        .join(PlantingSite)
    )
    seedling_query = municipality_filter(seedling_query, municipality)
    seedling_records = seedling_query.all()
    seedling_ids = [record.id for record in seedling_records]
    planted = sum(record.quantity_planted for record in seedling_records)

    latest_subquery = (
        db.session.query(
            MonitoringRecord.seedling_record_id,
            func.max(MonitoringRecord.monitoring_date).label("latest_date"),
        )
        .filter(MonitoringRecord.seedling_record_id.in_(seedling_ids))
        .group_by(MonitoringRecord.seedling_record_id)
        .subquery()
    )
    latest = (
        db.session.query(MonitoringRecord)
        .join(
            latest_subquery,
            (MonitoringRecord.seedling_record_id == latest_subquery.c.seedling_record_id)
            & (MonitoringRecord.monitoring_date == latest_subquery.c.latest_date),
        )
        .filter(MonitoringRecord.seedling_record_id.in_(seedling_ids))
        .all()
    )

    alive = sum(record.alive_count for record in latest)
    dead = sum(record.dead_count for record in latest)
    missing = sum(record.missing_count for record in latest)

    site_query = municipality_filter(PlantingSite.query, municipality)
    activity_query = db.session.query(PlantingActivity).join(PlantingSite)
    activity_query = municipality_filter(activity_query, municipality)

    return success({
        "total_sites": site_query.count(),
        "total_activities": activity_query.count(),
        "total_species": len({record.species_id for record in seedling_records}),
        "seedlings_planted": planted,
        "alive": alive,
        "dead": dead,
        "missing": missing,
        "overall_survival_rate": calculate_survival_rate(alive, planted),
    })


@reports_bp.get("/survival-by-site")
@jwt_required()
def survival_by_site():
    denied = admin_required()
    if denied:
        return denied
    municipality = request.args.get("municipality", "").strip()
    site_query = municipality_filter(PlantingSite.query, municipality)
    rows = []
    for site in site_query.order_by(PlantingSite.name).all():
        records = (
            SeedlingRecord.query
            .join(PlantingActivity)
            .filter(PlantingActivity.site_id == site.id)
            .all()
        )
        planted = sum(record.quantity_planted for record in records)
        alive = 0
        for record in records:
            latest = (
                MonitoringRecord.query
                .filter_by(seedling_record_id=record.id)
                .order_by(MonitoringRecord.monitoring_date.desc(), MonitoringRecord.id.desc())
                .first()
            )
            if latest:
                alive += latest.alive_count
        rows.append({
            "site_id": site.id,
            "site_name": site.name,
            "seedlings_planted": planted,
            "alive": alive,
            "survival_rate": calculate_survival_rate(alive, planted),
        })
    return success(rows)


@reports_bp.get("/survival-by-species")
@jwt_required()
def survival_by_species():
    denied = admin_required()
    if denied:
        return denied
    rows = []
    for species in TreeSpecies.query.order_by(TreeSpecies.name).all():
        records = SeedlingRecord.query.filter_by(species_id=species.id).all()
        planted = sum(record.quantity_planted for record in records)
        alive = 0
        for record in records:
            latest = (
                MonitoringRecord.query
                .filter_by(seedling_record_id=record.id)
                .order_by(MonitoringRecord.monitoring_date.desc(), MonitoringRecord.id.desc())
                .first()
            )
            if latest:
                alive += latest.alive_count
        rows.append({
            "species_id": species.id,
            "species_name": species.name,
            "color": species.to_dict()["color"],
            "seedlings_planted": planted,
            "alive": alive,
            "survival_rate": calculate_survival_rate(alive, planted),
        })
    return success(rows)
