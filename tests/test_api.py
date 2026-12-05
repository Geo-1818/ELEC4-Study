import pytest
from datetime import date

from app import create_app
from app.extensions import db
from app.models import MonitoringRecord, PlantingActivity, PlantingSite, SeedlingRecord, TreeSpecies, User
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    JWT_SECRET_KEY = "test-secret-key-with-at-least-32-characters"


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        admin = User(name="Admin", username="admin", role="admin")
        admin.set_password("Admin123!")
        db.session.add(admin)
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def token(client):
    response = client.post("/api/auth/login", json={"username": "admin", "password": "Admin123!"})
    assert response.status_code == 200
    return response.get_json()["data"]["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_and_health(client):
    root = client.get("/")
    assert root.status_code == 200
    assert root.get_json()["health"] == "/api/health"
    assert client.get("/api/health").get_json() == {"status": "ok"}
    response = client.post("/api/auth/login", json={"username": "admin", "password": "Admin123!"})
    assert response.status_code == 200
    assert "access_token" in response.get_json()["data"]


def test_survival_validation_and_calculation(client, token):
    response = client.post("/api/sites", headers=auth(token), json={
        "name": "Test Site",
        "municipality": "Lingayen",
    })
    assert response.status_code == 201
    site_id = response.get_json()["data"]["id"]

    with client.application.app_context():
        admin = User.query.filter_by(username="admin").first()
        activity = PlantingActivity(name="Test Planting", site_id=site_id, planting_date=date(2026, 7, 15))
        activity.created_by_id = admin.id
        species = TreeSpecies(name="Narra")
        db.session.add_all([activity, species])
        db.session.commit()
        seedling = SeedlingRecord(activity_id=activity.id, species_id=species.id, quantity_planted=50)
        db.session.add(seedling)
        db.session.commit()
        seedling_id = seedling.id

    invalid = client.post("/api/monitoring", headers=auth(token), json={
        "seedling_record_id": seedling_id,
        "monitoring_date": "2026-09-15",
        "alive_count": 40,
        "dead_count": 15,
        "missing_count": 0,
    })
    assert invalid.status_code == 422

    valid = client.post("/api/monitoring", headers=auth(token), json={
        "seedling_record_id": seedling_id,
        "monitoring_date": "2026-09-15",
        "alive_count": 40,
        "dead_count": 8,
        "missing_count": 2,
    })
    assert valid.status_code == 201
    assert valid.get_json()["data"]["survival_rate"] == 80.0
