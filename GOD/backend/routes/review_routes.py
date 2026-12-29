"""Guest reviews CRUD API routes with automatic room rating recalculation."""

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from pymongo import DESCENDING

from backend.auth import token_required
from backend.db import get_db
from backend.validators import clean_str, parse_object_id, serialize_review

reviews_bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")


def _recalculate_room_rating(db, room_id):
    reviews = list(db.reviews.find({"room_id": room_id}, {"rating": 1}))
    count = len(reviews)
    avg = round(sum(int(r["rating"]) for r in reviews) / count, 1) if count > 0 else 4.8
    db.rooms.update_one({"_id": room_id}, {"$set": {"rating": avg, "review_count": count}})


@reviews_bp.get("")
def list_reviews():
    db = get_db()
    query = {}

    room_id = request.args.get("room_id")
    if room_id:
        oid = parse_object_id(room_id)
        if not oid:
            return jsonify({"error": "Invalid room_id."}), 400
        query["room_id"] = oid

    limit = min(max(int(request.args.get("limit", 12)), 1), 50) if str(request.args.get("limit", "")).isdigit() else 12
    docs = list(db.reviews.find(query).sort("created_at", DESCENDING).limit(limit))
    return jsonify({"reviews": [serialize_review(r) for r in docs], "count": len(docs)})


@reviews_bp.post("")
@token_required
def create_review():
    data = request.get_json(silent=True) or {}
    db = get_db()

    room_oid = parse_object_id(data.get("room_id"))
    if not room_oid:
        return jsonify({"error": "Valid room_id is required."}), 400

    room = db.rooms.find_one({"_id": room_oid})
    if not room:
        return jsonify({"error": "Abode not found."}), 404

    try:
        rating = int(data.get("rating", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Rating must be a number between 1 and 5."}), 400
    if rating < 1 or rating > 5:
        return jsonify({"error": "Rating must be between 1 and 5."}), 400

    comment = clean_str(data.get("comment"), 800)
    if len(comment) < 10:
        return jsonify({"error": "Please write at least 10 characters in your review."}), 400

    review_doc = {
        "room_id": room["_id"],
        "room_title": room["title"],
        "user_id": g.current_user["_id"],
        "user_name": g.current_user.get("name", "Guest"),
        "rating": rating,
        "comment": comment,
        "created_at": datetime.now(timezone.utc),
    }

    result = db.reviews.insert_one(review_doc)
    review_doc["_id"] = result.inserted_id
    _recalculate_room_rating(db, room["_id"])

    return jsonify({"message": "Thank you for sharing your review!", "review": serialize_review(review_doc)}), 201


@reviews_bp.delete("/<review_id>")
@token_required
def delete_review(review_id):
    oid = parse_object_id(review_id)
    if not oid:
        return jsonify({"error": "Invalid review ID."}), 400

    db = get_db()
    existing = db.reviews.find_one({"_id": oid})
    if not existing:
        return jsonify({"error": "Review not found."}), 404

    is_admin = g.current_user.get("role") == "admin"
    if not is_admin and existing["user_id"] != g.current_user["_id"]:
        return jsonify({"error": "You can only delete your own reviews."}), 403

    room_id = existing["room_id"]
    db.reviews.delete_one({"_id": oid})
    _recalculate_room_rating(db, room_id)
    return jsonify({"message": "Review deleted successfully."})
