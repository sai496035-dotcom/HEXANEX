"""Rooms & suites CRUD, search, filter, and date availability API routes."""

import re
import uuid
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from pymongo import ASCENDING, DESCENDING

from backend.auth import admin_required
from backend.db import get_db
from backend.validators import (
    clean_str,
    parse_object_id,
    serialize_review,
    serialize_room,
    slugify,
    validate_date_range,
    validate_room_payload,
)

rooms_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")


def _get_booked_room_ids(check_in_str, check_out_str):
    """Return a set of room ObjectIds that have overlapping active bookings."""
    db = get_db()
    overlapping = db.bookings.find(
        {
            "status": {"$in": ["pending", "confirmed", "checked_in"]},
            "check_in": {"$lt": check_out_str},
            "check_out": {"$gt": check_in_str},
        },
        {"room_id": 1},
    )
    return {b["room_id"] for b in overlapping}


@rooms_bp.get("")
def list_rooms():
    db = get_db()
    query = {}

    search = clean_str(request.args.get("search"), 80)
    if search:
        safe = re.escape(search)
        regex = {"$regex": safe, "$options": "i"}
        query["$or"] = [
            {"title": regex},
            {"property_name": regex},
            {"city": regex},
            {"state": regex},
            {"room_type": regex},
            {"description": regex},
        ]

    city = clean_str(request.args.get("city"), 60)
    if city:
        query["city"] = {"$regex": f"^{re.escape(city)}$", "$options": "i"}

    room_type = clean_str(request.args.get("type"), 40)
    if room_type:
        query["room_type"] = {"$regex": f"^{re.escape(room_type)}$", "$options": "i"}

    amenity = clean_str(request.args.get("amenity"), 50)
    if amenity:
        query["amenities"] = {"$regex": re.escape(amenity), "$options": "i"}

    featured = request.args.get("featured")
    if featured and featured.lower() in ("true", "1", "yes"):
        query["featured"] = True

    price_filter = {}
    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")
    if min_price:
        try:
            price_filter["$gte"] = float(min_price)
        except ValueError:
            return jsonify({"error": "min_price must be a valid number."}), 400
    if max_price:
        try:
            price_filter["$lte"] = float(max_price)
        except ValueError:
            return jsonify({"error": "max_price must be a valid number."}), 400
    if price_filter:
        query["price_per_night"] = price_filter

    guests = request.args.get("guests")
    if guests:
        try:
            g_count = int(guests)
            if g_count > 0:
                query["max_guests"] = {"$gte": g_count}
        except ValueError:
            return jsonify({"error": "guests must be an integer."}), 400

    sort_key = request.args.get("sort", "featured")
    sort_map = {
        "price_asc": [("price_per_night", ASCENDING)],
        "price_desc": [("price_per_night", DESCENDING)],
        "rating_desc": [("rating", DESCENDING), ("review_count", DESCENDING)],
        "newest": [("created_at", DESCENDING)],
        "featured": [("featured", DESCENDING), ("rating", DESCENDING)],
    }
    sort_spec = sort_map.get(sort_key, sort_map["featured"])

    # Optional availability check by date range
    check_in_str = clean_str(request.args.get("check_in"), 20)
    check_out_str = clean_str(request.args.get("check_out"), 20)
    booked_ids = set()
    if check_in_str and check_out_str:
        _, _, _, err = validate_date_range(check_in_str, check_out_str, require_future=False)
        if err:
            return jsonify({"error": err}), 400
        booked_ids = _get_booked_room_ids(check_in_str, check_out_str)

    docs = list(db.rooms.find(query).sort(sort_spec))
    rooms = []
    for doc in docs:
        item = serialize_room(doc)
        if check_in_str and check_out_str:
            item["available_for_dates"] = doc.get("is_available", True) and (doc["_id"] not in booked_ids)
        else:
            item["available_for_dates"] = bool(doc.get("is_available", True))
        rooms.append(item)

    # Distinct cities and room types for populating filter dropdowns dynamically
    cities = sorted(db.rooms.distinct("city"))
    room_types = sorted(db.rooms.distinct("room_type"))

    return jsonify(
        {
            "rooms": rooms,
            "count": len(rooms),
            "filters": {"cities": cities, "types": room_types},
        }
    )


@rooms_bp.get("/<room_id>")
def get_room(room_id):
    db = get_db()
    oid = parse_object_id(room_id)
    doc = db.rooms.find_one({"_id": oid}) if oid else db.rooms.find_one({"slug": room_id})
    if not doc:
        return jsonify({"error": "Abode not found."}), 404

    reviews = [
        serialize_review(r)
        for r in db.reviews.find({"room_id": doc["_id"]}).sort("created_at", DESCENDING)
    ]

    # Return active reserved date ranges so the frontend can inform guests transparently
    active_bookings = list(
        db.bookings.find(
            {
                "room_id": doc["_id"],
                "status": {"$in": ["pending", "confirmed", "checked_in"]},
            },
            {"check_in": 1, "check_out": 1, "_id": 0},
        ).sort("check_in", ASCENDING)
    )

    room_data = serialize_room(doc)
    room_data["reviews"] = reviews
    room_data["reserved_ranges"] = active_bookings
    return jsonify({"room": room_data})


@rooms_bp.post("")
@admin_required
def create_room():
    data = request.get_json(silent=True) or {}
    cleaned, err = validate_room_payload(data, partial=False)
    if err:
        return jsonify({"error": err}), 400

    db = get_db()
    base_slug = slugify(f"{cleaned['city']}-{cleaned['title']}")
    slug = base_slug
    if db.rooms.find_one({"slug": slug}):
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

    now = datetime.now(timezone.utc)
    cleaned.update(
        {
            "slug": slug,
            "rating": 4.8,
            "review_count": 0,
            "created_at": now,
            "updated_at": now,
        }
    )

    result = db.rooms.insert_one(cleaned)
    created = db.rooms.find_one({"_id": result.inserted_id})
    return jsonify({"message": "New abode created successfully.", "room": serialize_room(created)}), 201


@rooms_bp.put("/<room_id>")
@admin_required
def update_room(room_id):
    oid = parse_object_id(room_id)
    if not oid:
        return jsonify({"error": "Invalid room ID."}), 400

    db = get_db()
    existing = db.rooms.find_one({"_id": oid})
    if not existing:
        return jsonify({"error": "Abode not found."}), 404

    data = request.get_json(silent=True) or {}
    cleaned, err = validate_room_payload(data, partial=True)
    if err:
        return jsonify({"error": err}), 400
    if not cleaned:
        return jsonify({"error": "No valid fields provided to update."}), 400

    cleaned["updated_at"] = datetime.now(timezone.utc)
    db.rooms.update_one({"_id": oid}, {"$set": cleaned})
    updated = db.rooms.find_one({"_id": oid})
    return jsonify({"message": "Abode updated successfully.", "room": serialize_room(updated)})


@rooms_bp.delete("/<room_id>")
@admin_required
def delete_room(room_id):
    oid = parse_object_id(room_id)
    if not oid:
        return jsonify({"error": "Invalid room ID."}), 400

    db = get_db()
    existing = db.rooms.find_one({"_id": oid})
    if not existing:
        return jsonify({"error": "Abode not found."}), 404

    active_count = db.bookings.count_documents(
        {
            "room_id": oid,
            "status": {"$in": ["pending", "confirmed", "checked_in"]},
        }
    )
    if active_count > 0:
        return (
            jsonify(
                {
                    "error": f"Cannot delete this abode while it has {active_count} active booking(s). "
                    "Cancel or complete them first, or mark the room unavailable."
                }
            ),
            409,
        )

    db.rooms.delete_one({"_id": oid})
    db.reviews.delete_many({"room_id": oid})
    return jsonify({"message": "Abode deleted successfully."})
