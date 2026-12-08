import os
from pathlib import Path

from flask import Flask, render_template, send_from_directory
from werkzeug.exceptions import HTTPException

from app.extensions import db, jwt
from app.routes.auth import auth_bp
from app.routes.crud import crud_bp
from app.routes.reports import reports_bp
from app.routes.users import users_bp
from app.utils.responses import error
from config import Config


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    db.init_app(app)
    jwt.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(crud_bp)
    app.register_blueprint(reports_bp)
    from app.routes.pipeline import pipeline_bp
    from app.routes.external import external_bp
    app.register_blueprint(pipeline_bp)
    app.register_blueprint(external_bp)

    @app.get("/")
    @app.get("/dashboard")
    @app.get("/sites")
    @app.get("/activities")
    @app.get("/species")
    @app.get("/seedlings")
    @app.get("/monitoring")
    @app.get("/analytics")
    @app.get("/map")
    @app.get("/users")
    @app.get("/pipeline")
    @app.get("/architecture")
    @app.get("/compare")
    def application():
        return render_template("app.html")

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/docs/architecture.html")
    def architecture_document():
        return send_from_directory(str(Path(app.root_path).parent), "docs/architecture.html")

    @app.errorhandler(404)
    def not_found(exc):
        return error("Resource or route not found", 404)

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return error(exc.description, exc.code)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    if os.getenv("AUTO_SEED", "false").lower() == "true":
        with app.app_context():
            db.create_all()
            from scripts.seed import seed_database
            if not __import__("app.models", fromlist=["User"]).User.query.first():
                seed_database(app=app)

    @app.cli.command("init-db")
    def init_db_command():
        with app.app_context():
            os.makedirs(app.instance_path, exist_ok=True)
            db.create_all()
            print("Database initialized.")

    return app
