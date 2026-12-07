import pytest

from app import create_app
from app.extensions import db
from app.models import User
from config import Config


class FrontendTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    JWT_SECRET_KEY = "frontend-test-secret-key-with-at-least-32-characters"


@pytest.fixture()
def frontend_client():
    app = create_app(FrontendTestConfig)
    with app.app_context():
        db.create_all()
        admin = User(name="Frontend Admin", username="frontend-admin", role="admin")
        admin.set_password("Frontend123!")
        db.session.add(admin)
        db.session.commit()
    client = app.test_client()
    yield client
    with app.app_context():
        db.drop_all()


@pytest.mark.parametrize("path", [
    "/",
    "/login",
    "/dashboard",
    "/sites",
    "/activities",
    "/species",
    "/seedlings",
    "/monitoring",
    "/analytics",
    "/map",
    "/users",
])
def test_frontend_routes_render(frontend_client, path):
    response = frontend_client.get(path)
    assert response.status_code == 200
    assert b"<!doctype html>" in response.data.lower()


def test_frontend_static_assets_are_available(frontend_client):
    css = frontend_client.get("/static/css/app.css")
    app_js = frontend_client.get("/static/js/app.js")
    login_js = frontend_client.get("/static/js/login.js")
    assert css.status_code == 200
    assert app_js.status_code == 200
    assert login_js.status_code == 200
    assert b"cs26_token" in login_js.data


def test_frontend_uses_valid_number_isnan(frontend_client):
    app_js = frontend_client.get("/static/js/app.js")
    assert b"Number.isNaN(date.getTime())" in app_js.data
    assert b"Number.isNaNaN" not in app_js.data
