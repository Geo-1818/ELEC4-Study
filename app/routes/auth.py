from flask import Blueprint
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from app.extensions import db
from app.models import User
from app.utils.responses import error, success
from app.utils.validation import required_json, required_string

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    try:
        data = required_json()
        name = required_string(data, "name", 120)
        username = required_string(data, "username", 80)
        password = required_string(data, "password", 255)
        if len(password) < 8:
            raise ValueError("password must be at least 8 characters")
    except ValueError as exc:
        return error(str(exc), 422)
    if User.query.filter_by(username=username).first():
        return error("Username already exists", 409)
    user = User(name=name, username=username, role="member")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return success({
        "access_token": token,
        "token_type": "Bearer",
        "user": user.to_dict(),
    }, 201, "Registration successful")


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
