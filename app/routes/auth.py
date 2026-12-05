from flask import Blueprint
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from app.extensions import db
from app.models import User
from app.utils.responses import error, success
from app.utils.validation import required_json, required_string

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    try:
        data = required_json()
        username = required_string(data, "username", 80)
        password = required_string(data, "password", 255)
    except ValueError as exc:
        return error(str(exc), 422)

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return error("Invalid username or password", 401)

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return success({
        "access_token": token,
        "token_type": "Bearer",
        "user": user.to_dict(),
    }, message="Login successful")


@auth_bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return error("User not found", 404)
    return success(user.to_dict())
