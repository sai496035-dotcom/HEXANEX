"""Newsletter & concierge inquiry API routes stored in MongoDB."""

from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from pymongo import DESCENDING

from backend.auth import admin_required
from backend.db import get_db
from backend.validators import clean_str, is_valid_email

inquiries_bp = Blueprint("inquiries", __name__, url_prefix="/api/inquiries")


@inquiries_bp.post("")
def create_inquiry():
    data = request.get_json(silent=True) or {}

    email = clean_str(data.get("email"), 120).lower()
    inquiry_type = clean_str(data.get("type"), 30).lower() or "newsletter"
    name = clean_str(data.get("name"), 80)
    message = clean_str(data.get("message"), 1000)

    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if inquiry_type not in ("newsletter", "contact"):
        inquiry_type = "contact"
    if inquiry_type == "contact" and len(message) < 5:
        return jsonify({"error": "Please enter a brief message for our concierge."}), 400

    db = get_db()
    if inquiry_type == "newsletter":
        existing = db.inquiries.find_one({"email": email, "type": "newsletter"})
        if existing:
            return jsonify({"message": "You are already subscribed to seasonal escapes."}), 200

    doc = {
        "type": inquiry_type,
        "name": name,
        "email": email,
        "message": message,
        "created_at": datetime.now(timezone.utc),
    }
    result = db.inquiries.insert_one(doc)

    msg = (
        "Thank you for subscribing to Blissful Abodes notes."
        if inquiry_type == "newsletter"
        else "Your inquiry has been received. Our concierge will reply shortly."
    )
    return jsonify({"message": msg, "id": str(result.inserted_id)}), 201


@inquiries_bp.get("")
@admin_required
def list_inquiries():
    docs = list(get_db().inquiries.find({}).sort("created_at", DESCENDING).limit(50))
    items = [
        {
            "id": str(d["_id"]),
            "type": d.get("type", "contact"),
            "name": d.get("name", ""),
            "email": d.get("email", ""),
            "message": d.get("message", ""),
            "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
        }
        for d in docs
    ]
    return jsonify({"inquiries": items, "count": len(items)})
