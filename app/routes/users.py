from flask import Blueprint
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app.extensions import db
from app.models import User
from app.utils.responses import error, success
from app.utils.validation import required_json, required_string

users_bp = Blueprint("users", __name__, url_prefix="/api/users")


def admin_required():
    if get_jwt().get("role") != "admin":
        return error("Administrator access required", 403)
    return None


@users_bp.get("")
@jwt_required()
def list_users():
    denied = admin_required()
    if denied:
        return denied
    users = User.query.order_by(User.name).all()
    return success([user.to_dict() for user in users])


@users_bp.post("")
@jwt_required()
def create_user():
    denied = admin_required()
    if denied:
        return denied
    try:
        data = required_json()
        name = required_string(data, "name", 120)
        username = required_string(data, "username", 80)
        password = required_string(data, "password", 255)
        role = data.get("role", "member")
        if role not in {"admin", "member"}:
            raise ValueError("role must be admin or member")
        if len(password) < 8:
            raise ValueError("password must be at least 8 characters")
    except ValueError as exc:
        return error(str(exc), 422)

    if User.query.filter_by(username=username).first():
        return error("Username already exists", 409)

    user = User(name=name, username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return success(user.to_dict(), 201, "User created")


@users_bp.get("/<int:user_id>")
@jwt_required()
def get_user(user_id):
    denied = admin_required()
    if denied:
        return denied
    user = db.session.get(User, user_id)
    if not user:
        return error("User not found", 404)
    return success(user.to_dict())


@users_bp.put("/<int:user_id>")
@jwt_required()
def update_user(user_id):
    denied = admin_required()
    if denied:
        return denied
    user = db.session.get(User, user_id)
    if not user:
        return error("User not found", 404)
    try:
        data = required_json()
        if "name" in data:
            user.name = required_string(data, "name", 120)
        if "username" in data:
            username = required_string(data, "username", 80)
            existing = User.query.filter_by(username=username).first()
            if existing and existing.id != user.id:
                return error("Username already exists", 409)
            user.username = username
        if "role" in data:
            if data["role"] not in {"admin", "member"}:
                raise ValueError("role must be admin or member")
            user.role = data["role"]
        if "password" in data:
            password = required_string(data, "password", 255)
            if len(password) < 8:
                raise ValueError("password must be at least 8 characters")
            user.set_password(password)
    except ValueError as exc:
        return error(str(exc), 422)
    db.session.commit()
    return success(user.to_dict(), message="User updated")


@users_bp.delete("/<int:user_id>")
@jwt_required()
def delete_user(user_id):
    denied = admin_required()
    if denied:
        return denied
    user = db.session.get(User, user_id)
    if not user:
        return error("User not found", 404)
    if user.id == int(get_jwt_identity()):
        return error("You cannot delete the currently logged-in user", 409)
    db.session.delete(user)
    db.session.commit()
    return success(message="User deleted")
