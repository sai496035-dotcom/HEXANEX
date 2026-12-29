"""Authentication utilities: password hashing, JWT tokens, and route guards."""

from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from backend.db import get_db
from backend.validators import parse_object_id


def hash_password(password):
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)


def create_access_token(user_doc):
    """Generate a signed HS256 JWT token for an authenticated user."""
    expires_hours = current_app.config.get("JWT_EXPIRES_HOURS", 24)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_doc["_id"]),
        "email": user_doc["email"],
        "role": user_doc.get("role", "guest"),
        "iat": now,
        "exp": now + timedelta(hours=expires_hours),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def decode_access_token(token):
    return jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])


def serialize_user(user_doc):
    """Return a JSON-safe user dictionary without the password hash."""
    return {
        "id": str(user_doc["_id"]),
        "name": user_doc.get("name", ""),
        "email": user_doc.get("email", ""),
        "phone": user_doc.get("phone", ""),
        "role": user_doc.get("role", "guest"),
        "created_at": user_doc["created_at"].isoformat() if user_doc.get("created_at") else None,
    }


def _extract_bearer_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


def token_required(fn):
    """Require a valid JWT access token and attach the user document to flask.g."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication required. Please log in."}), 401

        try:
            payload = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Your session has expired. Please log in again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid authentication token."}), 401

        user_id = parse_object_id(payload.get("sub"))
        if not user_id:
            return jsonify({"error": "Invalid authentication token subject."}), 401

        user = get_db().users.find_one({"_id": user_id})
        if not user:
            return jsonify({"error": "User account no longer exists."}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    """Require an authenticated user with the 'admin' role."""

    @wraps(fn)
    @token_required
    def wrapper(*args, **kwargs):
        if g.current_user.get("role") != "admin":
            return jsonify({"error": "Admin privileges are required for this action."}), 403
        return fn(*args, **kwargs)

    return wrapper
