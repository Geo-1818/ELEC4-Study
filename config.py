import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    if not SECRET_KEY:
        if FLASK_ENV == "production":
            raise RuntimeError("SECRET_KEY is required when FLASK_ENV=production")
        SECRET_KEY = "development-secret"
    if not JWT_SECRET_KEY:
        if FLASK_ENV == "production":
            raise RuntimeError("JWT_SECRET_KEY is required when FLASK_ENV=production")
        JWT_SECRET_KEY = "development-jwt-secret"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'cs26.db'}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_TOKEN_LOCATION = ["headers"]
