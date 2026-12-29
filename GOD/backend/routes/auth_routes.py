"""Authentication API routes: register, login, profile update, logout."""

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from pymongo.errors import DuplicateKeyError

from backend.auth import (
    create_access_token,
    hash_password,
    serialize_user,
    token_required,
    verify_password,
)
from backend.db import get_db
from backend.validators import clean_str, is_valid_email, is_valid_phone

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}

    name = clean_str(data.get("name"), 80)
    email = clean_str(data.get("email"), 120).lower()
    password = str(data.get("password") or "")
    phone = clean_str(data.get("phone"), 25)

    if len(name) < 2:
        return jsonify({"error": "Please enter your full name (at least 2 characters)."}), 400
    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400
    if not is_valid_phone(phone):
        return jsonify({"error": "Please enter a valid phone number."}), 400

    db = get_db()
    if db.users.find_one({"email": email}):
        return jsonify({"error": "An account with this email already exists."}), 409

    user_doc = {
        "name": name,
        "email": email,
        "phone": phone,
        "password_hash": hash_password(password),
        "role": "guest",  # Always assign lowest privilege on self-registration
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db.users.insert_one(user_doc)
    except DuplicateKeyError:
        return jsonify({"error": "An account with this email already exists."}), 409

    user_doc["_id"] = result.inserted_id
    token = create_access_token(user_doc)

    return (
        jsonify(
            {
                "message": "Account created successfully. Welcome to Blissful Abodes!",
                "token": token,
                "user": serialize_user(user_doc),
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    email = clean_str(data.get("email"), 120).lower()
    password = str(data.get("password") or "")

    if not is_valid_email(email) or not password:
        return jsonify({"error": "Please provide both a valid email and password."}), 400

    user = get_db().users.find_one({"email": email})
    if not user or not verify_password(user.get("password_hash", ""), password):
        return jsonify({"error": "Invalid email or password."}), 401

    token = create_access_token(user)
    return jsonify(
        {
            "message": f"Welcome back, {user['name']}!",
            "token": token,
            "user": serialize_user(user),
        }
    )


@auth_bp.get("/me")
@token_required
def get_me():
    return jsonify({"user": serialize_user(g.current_user)})


@auth_bp.put("/me")
@token_required
def update_me():
    data = request.get_json(silent=True) or {}
    updates = {}

    if "name" in data:
        name = clean_str(data.get("name"), 80)
        if len(name) < 2:
            return jsonify({"error": "Name must be at least 2 characters."}), 400
        updates["name"] = name

    if "phone" in data:
        phone = clean_str(data.get("phone"), 25)
        if not is_valid_phone(phone):
            return jsonify({"error": "Please enter a valid phone number."}), 400
        updates["phone"] = phone

    new_password = data.get("new_password")
    if new_password:
        current_password = str(data.get("current_password") or "")
        if not verify_password(g.current_user.get("password_hash", ""), current_password):
            return jsonify({"error": "Current password is incorrect."}), 400
        if len(str(new_password)) < 6:
            return jsonify({"error": "New password must be at least 6 characters long."}), 400
        updates["password_hash"] = hash_password(str(new_password))

    if not updates:
        return jsonify({"error": "No valid fields provided to update."}), 400

    db = get_db()
    db.users.update_one({"_id": g.current_user["_id"]}, {"$set": updates})
    updated_user = db.users.find_one({"_id": g.current_user["_id"]})

    return jsonify(
        {
            "message": "Profile updated successfully.",
            "user": serialize_user(updated_user),
        }
    )


@auth_bp.post("/logout")
def logout():
    return jsonify({"message": "Logged out successfully."})
