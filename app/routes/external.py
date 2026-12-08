from datetime import date
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models import PlantingSite
from app.services.external_api import ExternalAPI
from app.utils.responses import error, success
from pipeline.exceptions import ExternalServiceError

external_bp = Blueprint("external", __name__, url_prefix="/api")
external_api = ExternalAPI()


@external_bp.get("/sites/<int:site_id>/weather")
@jwt_required()
def site_weather(site_id):
    site = PlantingSite.query.get(site_id)
    if not site:
        return error("Planting site not found", 404)
    if site.latitude is None or site.longitude is None:
        return error("Planting site has no coordinates", 400)
    start = request.args.get("start", "2025-01-01")
    end = request.args.get("end", date.today().isoformat())
    try:
        date.fromisoformat(start)
        date.fromisoformat(end)
        return success(external_api.weather(site.latitude, site.longitude, start, end))
    except ValueError:
        return error("start and end must be valid YYYY-MM-DD dates", 400)
    except ExternalServiceError as exc:
        return error(str(exc), 503)


@external_bp.get("/species/lookup")
@jwt_required()
def species_lookup():
    name = (request.args.get("name") or "").strip()
    if not name:
        return error("name is required", 400)
    try:
        return success(external_api.lookup_species(name))
    except ExternalServiceError as exc:
        return error(str(exc), 503)
