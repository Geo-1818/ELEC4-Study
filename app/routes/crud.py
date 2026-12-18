import csv
import io

from flask import Blueprint, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app.extensions import db
from app.models import (
    MonitoringRecord,
    PlantingActivity,
    PlantingSite,
    SeedlingRecord,
    TreeSpecies,
)
from app.services.survival_service import validate_monitoring_counts
from app.utils.responses import error, success
from app.utils.validation import (
    integer,
    optional_float,
    optional_string,
    parse_date,
    required_json,
    required_string,
)

crud_bp = Blueprint("crud", __name__, url_prefix="/api")


def optional_color(data):
    value = optional_string(data, "color", 7)
    if value is not None and (
        len(value) != 7
        or value[0] != "#"
        or any(character not in "0123456789abcdefABCDEF" for character in value[1:])
    ):
        raise ValueError("color must be a valid hex color")
    return value


def paginated(query):
    try:
        page = max(int(request.args.get("page", "1")), 1)
        per_page = min(max(int(request.args.get("per_page", "50")), 1), 100)
    except ValueError:
        raise ValueError("page and per_page must be integers")
    return query.limit(per_page).offset((page - 1) * per_page).all()


def paginated_with_metadata(query):
    try:
        page = max(int(request.args.get("page", "1")), 1)
        per_page = min(max(int(request.args.get("per_page", "50")), 1), 100)
    except ValueError:
        raise ValueError("page and per_page must be integers")
    total = query.count()
    rows = query.limit(per_page).offset((page - 1) * per_page).all()
    return rows, {
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": (total + per_page - 1) // per_page,
    }


def monitoring_admin_only():
    if get_jwt().get("role") != "admin":
        return error("Administrator access required", 403)
    return None


@crud_bp.get("/sites")
@jwt_required()
def list_sites():
    try:
        sites = paginated(PlantingSite.query.order_by(PlantingSite.name))
    except ValueError as exc:
        return error(str(exc), 400)
    return success([site.to_dict() for site in sites])


@crud_bp.post("/sites")
@jwt_required()
def create_site():
    try:
        data = required_json()
        values = {
            "name": required_string(data, "name", 150),
            "address": optional_string(data, "address", 255),
            "municipality": optional_string(data, "municipality", 100),
            "province": optional_string(data, "province", 100),
            "latitude": optional_float(data, "latitude"),
            "longitude": optional_float(data, "longitude"),
            "area_hectares": optional_float(data, "area_hectares"),
        }
    except ValueError as exc:
        return error(str(exc), 422)
    site = PlantingSite(**values)
    db.session.add(site)
    db.session.commit()
    return success(site.to_dict(), 201, "Planting site created")


@crud_bp.get("/sites/<int:site_id>")
@jwt_required()
def get_site(site_id):
    site = db.session.get(PlantingSite, site_id)
    if not site:
        return error("Planting site not found", 404)
    return success(site.to_dict())


@crud_bp.put("/sites/<int:site_id>")
@jwt_required()
def update_site(site_id):
    site = db.session.get(PlantingSite, site_id)
    if not site:
        return error("Planting site not found", 404)
    try:
        data = required_json()
        for field in ("address", "municipality", "province"):
            if field in data:
                setattr(site, field, optional_string(data, field, 255 if field == "address" else 100))
        if "name" in data:
            site.name = required_string(data, "name", 150)
        for field in ("latitude", "longitude", "area_hectares"):
            if field in data:
                setattr(site, field, optional_float(data, field))
    except ValueError as exc:
        return error(str(exc), 422)
    db.session.commit()
    return success(site.to_dict(), message="Planting site updated")


@crud_bp.delete("/sites/<int:site_id>")
@jwt_required()
def delete_site(site_id):
    site = db.session.get(PlantingSite, site_id)
    if not site:
        return error("Planting site not found", 404)
    db.session.delete(site)
    db.session.commit()
    return "", 204


@crud_bp.get("/activities")
@jwt_required()
def list_activities():
    try:
        activities = paginated(PlantingActivity.query.order_by(PlantingActivity.planting_date.desc()))
    except ValueError as exc:
        return error(str(exc), 400)
    return success([activity.to_dict() for activity in activities])


@crud_bp.post("/activities")
@jwt_required()
def create_activity():
    try:
        data = required_json()
        name = required_string(data, "name", 150)
        site_id = integer(data, "site_id", 1)
        planting_date = parse_date(data.get("planting_date"), "planting_date")
        notes = optional_string(data, "notes")
    except ValueError as exc:
        return error(str(exc), 422)
    if not db.session.get(PlantingSite, site_id):
        return error("Planting site not found", 404)
    activity = PlantingActivity(
        name=name,
        site_id=site_id,
        planting_date=planting_date,
        notes=notes,
        created_by_id=int(get_jwt_identity()),
    )
    db.session.add(activity)
    db.session.commit()
    return success(activity.to_dict(), 201, "Planting activity created")


@crud_bp.get("/activities/<int:activity_id>")
@jwt_required()
def get_activity(activity_id):
    activity = db.session.get(PlantingActivity, activity_id)
    if not activity:
        return error("Planting activity not found", 404)
    return success(activity.to_dict())


@crud_bp.put("/activities/<int:activity_id>")
@jwt_required()
def update_activity(activity_id):
    activity = db.session.get(PlantingActivity, activity_id)
    if not activity:
        return error("Planting activity not found", 404)
    try:
        data = required_json()
        if "name" in data:
            activity.name = required_string(data, "name", 150)
        if "site_id" in data:
            site_id = integer(data, "site_id", 1)
            if not db.session.get(PlantingSite, site_id):
                return error("Planting site not found", 404)
            activity.site_id = site_id
        if "planting_date" in data:
            activity.planting_date = parse_date(data["planting_date"], "planting_date")
        if "notes" in data:
            activity.notes = optional_string(data, "notes")
    except ValueError as exc:
        return error(str(exc), 422)
    db.session.commit()
    return success(activity.to_dict(), message="Planting activity updated")


@crud_bp.delete("/activities/<int:activity_id>")
@jwt_required()
def delete_activity(activity_id):
    activity = db.session.get(PlantingActivity, activity_id)
    if not activity:
        return error("Planting activity not found", 404)
    db.session.delete(activity)
    db.session.commit()
    db.session.commit()
    return "", 204


@crud_bp.get("/species")
@jwt_required()
def list_species():
    try:
        species = paginated(TreeSpecies.query.order_by(TreeSpecies.name))
    except ValueError as exc:
        return error(str(exc), 400)
    return success([item.to_dict() for item in species])


@crud_bp.post("/species")
@jwt_required()
def create_species():
    try:
        data = required_json()
        name = required_string(data, "name", 150)
        scientific_name = optional_string(data, "scientific_name", 150)
        description = optional_string(data, "description")
        color = optional_color(data)
    except ValueError as exc:
        return error(str(exc), 422)
    species = TreeSpecies(name=name, scientific_name=scientific_name, description=description, color=color)
    db.session.add(species)
    db.session.commit()
    return success(species.to_dict(), 201, "Tree species created")


@crud_bp.get("/species/<int:species_id>")
@jwt_required()
def get_species(species_id):
    species = db.session.get(TreeSpecies, species_id)
    if not species:
        return error("Tree species not found", 404)
    return success(species.to_dict())


@crud_bp.put("/species/<int:species_id>")
@jwt_required()
def update_species(species_id):
    species = db.session.get(TreeSpecies, species_id)
    if not species:
        return error("Tree species not found", 404)
    try:
        data = required_json()
        if "name" in data:
            species.name = required_string(data, "name", 150)
        if "scientific_name" in data:
            species.scientific_name = optional_string(data, "scientific_name", 150)
        if "description" in data:
            species.description = optional_string(data, "description")
        if "color" in data:
            species.color = optional_color(data)
    except ValueError as exc:
        return error(str(exc), 422)
    db.session.commit()
    return success(species.to_dict(), message="Tree species updated")


@crud_bp.delete("/species/<int:species_id>")
@jwt_required()
def delete_species(species_id):
    species = db.session.get(TreeSpecies, species_id)
    if not species:
        return error("Tree species not found", 404)
    db.session.delete(species)
    db.session.commit()
    db.session.commit()
    return "", 204


@crud_bp.get("/seedlings")
@jwt_required()
def list_seedlings():
    try:
        records = paginated(SeedlingRecord.query.order_by(SeedlingRecord.id.desc()))
    except ValueError as exc:
        return error(str(exc), 400)
    return success([record.to_dict() for record in records])


@crud_bp.post("/seedlings")
@jwt_required()
def create_seedling_record():
    try:
        data = required_json()
        activity_id = integer(data, "activity_id", 1)
        species_id = integer(data, "species_id", 1)
        quantity = integer(data, "quantity_planted", 0)
    except ValueError as exc:
        return error(str(exc), 422)
    if not db.session.get(PlantingActivity, activity_id):
        return error("Planting activity not found", 404)
    if not db.session.get(TreeSpecies, species_id):
        return error("Tree species not found", 404)
    record = SeedlingRecord(activity_id=activity_id, species_id=species_id, quantity_planted=quantity)
    db.session.add(record)
    db.session.commit()
    return success(record.to_dict(), 201, "Seedling record created")


@crud_bp.get("/seedlings/<int:record_id>")
@jwt_required()
def get_seedling(record_id):
    record = db.session.get(SeedlingRecord, record_id)
    if not record:
        return error("Seedling record not found", 404)
    return success(record.to_dict())


@crud_bp.put("/seedlings/<int:record_id>")
@jwt_required()
def update_seedling(record_id):
    record = db.session.get(SeedlingRecord, record_id)
    if not record:
        return error("Seedling record not found", 404)
    try:
        data = required_json()
        if "activity_id" in data:
            activity_id = integer(data, "activity_id", 1)
            if not db.session.get(PlantingActivity, activity_id):
                return error("Planting activity not found", 404)
            record.activity_id = activity_id
        if "species_id" in data:
            species_id = integer(data, "species_id", 1)
            if not db.session.get(TreeSpecies, species_id):
                return error("Tree species not found", 404)
            record.species_id = species_id
        if "quantity_planted" in data:
            record.quantity_planted = integer(data, "quantity_planted", 0)
    except ValueError as exc:
        return error(str(exc), 422)
    db.session.commit()
    return success(record.to_dict(), message="Seedling record updated")


@crud_bp.delete("/seedlings/<int:record_id>")
@jwt_required()
def delete_seedling(record_id):
    record = db.session.get(SeedlingRecord, record_id)
    if not record:
        return error("Seedling record not found", 404)
    db.session.delete(record)
    db.session.commit()
    db.session.commit()
    return "", 204


@crud_bp.get("/monitoring")
@jwt_required()
def list_monitoring():
    denied = monitoring_admin_only()
    if denied:
        return denied
    try:
        records, pagination = paginated_with_metadata(
            MonitoringRecord.query.order_by(
                MonitoringRecord.monitoring_date.desc(),
                MonitoringRecord.id.desc(),
            )
        )
    except ValueError as exc:
        return error(str(exc), 400)
    return success([record.to_dict() for record in records], pagination=pagination)


@crud_bp.post("/monitoring/import")
@jwt_required()
def import_monitoring():
    denied = monitoring_admin_only()
    if denied:
        return denied

    uploaded = request.files.get("file")
    if not uploaded:
        return error("A CSV file is required", 400)
    if not uploaded.filename.lower().endswith(".csv"):
        return error("Only CSV files are accepted", 400)

    try:
        content = uploaded.stream.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content))
        rows = list(reader)
    except UnicodeDecodeError:
        return error("The CSV file must use UTF-8 encoding", 400)
    except csv.Error as exc:
        return error(f"Could not read the CSV file: {exc}", 400)

    required_headers = {
        "seedling_record_id",
        "monitoring_date",
        "alive_count",
        "dead_count",
        "missing_count",
    }
    headers = set(reader.fieldnames or [])
    missing_headers = sorted(required_headers - headers)
    if missing_headers:
        return error(
            f"Missing required CSV columns: {', '.join(missing_headers)}",
            400,
        )

    seedling_ids = {
        row.id for row in db.session.query(SeedlingRecord.id).filter(
            SeedlingRecord.id.in_([
                int(row["seedling_record_id"])
                for row in rows
                if str(row.get("seedling_record_id", "")).strip().isdigit()
            ])
        ).all()
    }
    imported = []
    rejected = []
    for row_number, row in enumerate(rows, start=2):
        try:
            seedling_record_id = int(str(row.get("seedling_record_id", "")).strip())
            if seedling_record_id < 1:
                raise ValueError("seedling_record_id must be a positive integer")
            if seedling_record_id not in seedling_ids:
                raise ValueError("seedling_record_id does not exist")

            monitoring_date = parse_date(
                str(row.get("monitoring_date", "")).strip(),
                "monitoring_date",
            )
            alive = int(str(row.get("alive_count", "")).strip())
            dead = int(str(row.get("dead_count", "")).strip())
            missing = int(str(row.get("missing_count", "")).strip())
            if alive < 0 or dead < 0 or missing < 0:
                raise ValueError("counts must be non-negative integers")

            seedling_record = db.session.get(SeedlingRecord, seedling_record_id)
            validate_monitoring_counts(
                alive,
                dead,
                missing,
                seedling_record.quantity_planted,
            )
            notes = str(row.get("notes", "")).strip() or None
            imported.append(MonitoringRecord(
                seedling_record_id=seedling_record_id,
                monitoring_date=monitoring_date,
                alive_count=alive,
                dead_count=dead,
                missing_count=missing,
                notes=notes,
            ))
        except (ValueError, TypeError) as exc:
            rejected.append({"row": row_number, "reason": str(exc)})

    db.session.add_all(imported)
    db.session.commit()
    return success({
        "imported": len(imported),
        "rejected": rejected,
    })


@crud_bp.post("/monitoring")
@jwt_required()
def create_monitoring():
    denied = monitoring_admin_only()
    if denied:
        return denied
    try:
        data = required_json()
        seedling_record_id = integer(data, "seedling_record_id", 1)
        monitoring_date = parse_date(data.get("monitoring_date"), "monitoring_date")
        alive = integer(data, "alive_count", 0)
        dead = integer(data, "dead_count", 0)
        missing = integer(data, "missing_count", 0)
        notes = optional_string(data, "notes")
    except ValueError as exc:
        return error(str(exc), 422)

    seedling_record = db.session.get(SeedlingRecord, seedling_record_id)
    if not seedling_record:
        return error("Seedling record not found", 404)
    try:
        validate_monitoring_counts(alive, dead, missing, seedling_record.quantity_planted)
    except ValueError as exc:
        return error(str(exc), 422)

    record = MonitoringRecord(
        seedling_record_id=seedling_record_id,
        monitoring_date=monitoring_date,
        alive_count=alive,
        dead_count=dead,
        missing_count=missing,
        notes=notes,
    )
    db.session.add(record)
    db.session.commit()
    return success(record.to_dict(), 201, "Monitoring record created")


@crud_bp.get("/monitoring/<int:record_id>")
@jwt_required()
def get_monitoring(record_id):
    denied = monitoring_admin_only()
    if denied:
        return denied
    record = db.session.get(MonitoringRecord, record_id)
    if not record:
        return error("Monitoring record not found", 404)
    return success(record.to_dict())


@crud_bp.put("/monitoring/<int:record_id>")
@jwt_required()
def update_monitoring(record_id):
    denied = monitoring_admin_only()
    if denied:
        return denied
    record = db.session.get(MonitoringRecord, record_id)
    if not record:
        return error("Monitoring record not found", 404)
    try:
        data = required_json()
        if "seedling_record_id" in data:
            seedling_record_id = integer(data, "seedling_record_id", 1)
            seedling_record = db.session.get(SeedlingRecord, seedling_record_id)
            if not seedling_record:
                return error("Seedling record not found", 404)
            record.seedling_record_id = seedling_record_id
        if "monitoring_date" in data:
            record.monitoring_date = parse_date(data["monitoring_date"], "monitoring_date")
        if "notes" in data:
            record.notes = optional_string(data, "notes")

        alive = data.get("alive_count", record.alive_count)
        dead = data.get("dead_count", record.dead_count)
        missing = data.get("missing_count", record.missing_count)
        alive = integer({"alive_count": alive}, "alive_count", 0)
        dead = integer({"dead_count": dead}, "dead_count", 0)
        missing = integer({"missing_count": missing}, "missing_count", 0)
        seedling_record = db.session.get(SeedlingRecord, record.seedling_record_id)
        validate_monitoring_counts(alive, dead, missing, seedling_record.quantity_planted)
        record.alive_count = alive
        record.dead_count = dead
        record.missing_count = missing
    except ValueError as exc:
        return error(str(exc), 422)
    db.session.commit()
    return success(record.to_dict(), message="Monitoring record updated")


@crud_bp.delete("/monitoring/<int:record_id>")
@jwt_required()
def delete_monitoring(record_id):
    denied = monitoring_admin_only()
    if denied:
        return denied
    record = db.session.get(MonitoringRecord, record_id)
    if not record:
        return error("Monitoring record not found", 404)
    db.session.delete(record)
    db.session.commit()
    db.session.commit()
    return "", 204
