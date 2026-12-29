"""Bookings CRUD API routes with overlap checking and server-side pricing."""

import random
import re
from datetime import datetime, timezone
from flask import Blueprint, current_app, g, jsonify, request
from pymongo import DESCENDING

from backend.auth import token_required
from backend.db import get_db
from backend.validators import (
    VALID_BOOKING_STATUSES,
    clean_str,
    is_valid_email,
    is_valid_phone,
    parse_object_id,
    serialize_booking,
    validate_date_range,
)

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


def _generate_booking_ref(db):
    year = datetime.now(timezone.utc).year
    for _ in range(10):
        ref = f"BA-{year}-{random.randint(1000, 9999)}"
        if not db.bookings.find_one({"booking_ref": ref}):
            return ref
    return f"BA-{year}-{random.randint(10000, 99999)}"


def _has_date_conflict(db, room_id, check_in_str, check_out_str, exclude_booking_id=None):
    query = {
        "room_id": room_id,
        "status": {"$in": ["pending", "confirmed", "checked_in"]},
        "check_in": {"$lt": check_out_str},
        "check_out": {"$gt": check_in_str},
    }
    if exclude_booking_id is not None:
        query["_id"] = {"$ne": exclude_booking_id}
    return db.bookings.find_one(query) is not None


def _calculate_pricing(price_per_night, nights):
    tax_rate = current_app.config.get("TAX_RATE", 0.12)
    subtotal = round(float(price_per_night) * int(nights), 2)
    taxes = round(subtotal * tax_rate, 2)
    total = round(subtotal + taxes, 2)
    return subtotal, taxes, total


@bookings_bp.get("")
@token_required
def list_bookings():
    db = get_db()
    query = {}
    is_admin = g.current_user.get("role") == "admin"

    if not is_admin:
        query["user_id"] = g.current_user["_id"]

    status = clean_str(request.args.get("status"), 30).lower()
    if status and status != "all":
        if status not in VALID_BOOKING_STATUSES:
            return jsonify({"error": f"Invalid status filter: {status}."}), 400
        query["status"] = status

    search = clean_str(request.args.get("search"), 80)
    if search:
        regex = {"$regex": re.escape(search), "$options": "i"}
        query["$or"] = [
            {"booking_ref": regex},
            {"room_title": regex},
            {"guest_name": regex},
            {"guest_email": regex},
            {"room_city": regex},
        ]

    docs = list(db.bookings.find(query).sort("created_at", DESCENDING))
    return jsonify({"bookings": [serialize_booking(b) for b in docs], "count": len(docs)})


@bookings_bp.get("/<booking_id>")
@token_required
def get_booking(booking_id):
    oid = parse_object_id(booking_id)
    if not oid:
        return jsonify({"error": "Invalid booking ID."}), 400

    doc = get_db().bookings.find_one({"_id": oid})
    if not doc:
        return jsonify({"error": "Booking not found."}), 404

    is_admin = g.current_user.get("role") == "admin"
    if not is_admin and doc["user_id"] != g.current_user["_id"]:
        return jsonify({"error": "You do not have permission to view this booking."}), 403

    return jsonify({"booking": serialize_booking(doc)})


@bookings_bp.post("")
@token_required
def create_booking():
    data = request.get_json(silent=True) or {}
    db = get_db()

    room_oid = parse_object_id(data.get("room_id"))
    if not room_oid:
        return jsonify({"error": "Please select a valid room."}), 400

    room = db.rooms.find_one({"_id": room_oid})
    if not room:
        return jsonify({"error": "Selected abode does not exist."}), 404
    if not room.get("is_available", True):
        return jsonify({"error": "This abode is currently unavailable for booking."}), 409

    max_nights = current_app.config.get("MAX_STAY_NIGHTS", 30)
    check_in, check_out, nights, err = validate_date_range(
        data.get("check_in"), data.get("check_out"), max_nights=max_nights, require_future=True
    )
    if err:
        return jsonify({"error": err}), 400

    try:
        guests = int(data.get("guests", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "Number of guests must be a valid integer."}), 400
    if guests < 1 or guests > int(room.get("max_guests", 2)):
        return (
            jsonify(
                {
                    "error": f"Guest count must be between 1 and {room.get('max_guests', 2)} for this abode."
                }
            ),
            400,
        )

    guest_name = clean_str(data.get("guest_name"), 80) or g.current_user.get("name", "")
    guest_email = (clean_str(data.get("guest_email"), 120) or g.current_user.get("email", "")).lower()
    guest_phone = clean_str(data.get("guest_phone"), 25) or g.current_user.get("phone", "")
    special_requests = clean_str(data.get("special_requests"), 600)

    if len(guest_name) < 2:
        return jsonify({"error": "Guest name is required."}), 400
    if not is_valid_email(guest_email):
        return jsonify({"error": "Please provide a valid guest email address."}), 400
    if not is_valid_phone(guest_phone):
        return jsonify({"error": "Please provide a valid phone number."}), 400

    ci_str = check_in.isoformat()
    co_str = check_out.isoformat()
    if _has_date_conflict(db, room_oid, ci_str, co_str):
        return (
            jsonify(
                {
                    "error": "Sorry, this abode is already reserved for one or more of your selected dates. "
                    "Please choose different dates."
                }
            ),
            409,
        )

    subtotal, taxes, total_price = _calculate_pricing(room["price_per_night"], nights)
    now = datetime.now(timezone.utc)

    booking_doc = {
        "booking_ref": _generate_booking_ref(db),
        "user_id": g.current_user["_id"],
        "room_id": room["_id"],
        "room_title": room["title"],
        "property_name": room["property_name"],
        "room_city": room["city"],
        "room_image": room.get("image_url", "/images/room-ocean-suite.jpg"),
        "guest_name": guest_name,
        "guest_email": guest_email,
        "guest_phone": guest_phone,
        "check_in": ci_str,
        "check_out": co_str,
        "nights": nights,
        "guests": guests,
        "price_per_night": float(room["price_per_night"]),
        "subtotal": subtotal,
        "taxes": taxes,
        "total_price": total_price,
        "special_requests": special_requests,
        "status": "confirmed",
        "created_at": now,
        "updated_at": now,
    }

    result = db.bookings.insert_one(booking_doc)
    booking_doc["_id"] = result.inserted_id
    return (
        jsonify(
            {
                "message": f"Booking confirmed! Reference: {booking_doc['booking_ref']}",
                "booking": serialize_booking(booking_doc),
            }
        ),
        201,
    )


@bookings_bp.put("/<booking_id>")
@token_required
def update_booking(booking_id):
    oid = parse_object_id(booking_id)
    if not oid:
        return jsonify({"error": "Invalid booking ID."}), 400

    db = get_db()
    existing = db.bookings.find_one({"_id": oid})
    if not existing:
        return jsonify({"error": "Booking not found."}), 404

    is_admin = g.current_user.get("role") == "admin"
    if not is_admin and existing["user_id"] != g.current_user["_id"]:
        return jsonify({"error": "You do not have permission to edit this booking."}), 403

    if not is_admin and existing.get("status") in ("cancelled", "completed"):
        return jsonify({"error": "Cancelled or completed bookings cannot be modified."}), 400

    data = request.get_json(silent=True) or {}
    updates = {}

    room = db.rooms.find_one({"_id": existing["room_id"]})
    max_guests = int(room.get("max_guests", 6)) if room else 6
    price_per_night = float(room["price_per_night"]) if room else float(existing["price_per_night"])

    # Update dates if provided
    new_ci_str = data.get("check_in", existing["check_in"])
    new_co_str = data.get("check_out", existing["check_out"])
    if "check_in" in data or "check_out" in data:
        max_nights = current_app.config.get("MAX_STAY_NIGHTS", 30)
        check_in, check_out, nights, err = validate_date_range(
            new_ci_str, new_co_str, max_nights=max_nights, require_future=not is_admin
        )
        if err:
            return jsonify({"error": err}), 400

        ci_iso = check_in.isoformat()
        co_iso = check_out.isoformat()
        if _has_date_conflict(db, existing["room_id"], ci_iso, co_iso, exclude_booking_id=oid):
            return jsonify({"error": "Those dates overlap with another reservation."}), 409

        subtotal, taxes, total = _calculate_pricing(price_per_night, nights)
        updates.update(
            {
                "check_in": ci_iso,
                "check_out": co_iso,
                "nights": nights,
                "price_per_night": price_per_night,
                "subtotal": subtotal,
                "taxes": taxes,
                "total_price": total,
            }
        )

    if "guests" in data:
        try:
            guests = int(data.get("guests"))
        except (TypeError, ValueError):
            return jsonify({"error": "Guests must be a valid integer."}), 400
        if guests < 1 or guests > max_guests:
            return jsonify({"error": f"Guests must be between 1 and {max_guests}."}), 400
        updates["guests"] = guests

    if "special_requests" in data:
        updates["special_requests"] = clean_str(data.get("special_requests"), 600)

    if "guest_phone" in data:
        phone = clean_str(data.get("guest_phone"), 25)
        if not is_valid_phone(phone):
            return jsonify({"error": "Please enter a valid phone number."}), 400
        updates["guest_phone"] = phone

    if "status" in data:
        status = clean_str(data.get("status"), 30).lower()
        if status not in VALID_BOOKING_STATUSES:
            return jsonify({"error": f"Invalid status: {status}."}), 400
        if not is_admin and status != "cancelled":
            return jsonify({"error": "Only administrators can change status to that value."}), 403
        updates["status"] = status

    if not updates:
        return jsonify({"error": "No valid fields provided to update."}), 400

    updates["updated_at"] = datetime.now(timezone.utc)
    db.bookings.update_one({"_id": oid}, {"$set": updates})
    updated = db.bookings.find_one({"_id": oid})
    return jsonify({"message": "Booking updated successfully.", "booking": serialize_booking(updated)})


@bookings_bp.patch("/<booking_id>/cancel")
@token_required
def cancel_booking(booking_id):
    oid = parse_object_id(booking_id)
    if not oid:
        return jsonify({"error": "Invalid booking ID."}), 400

    db = get_db()
    existing = db.bookings.find_one({"_id": oid})
    if not existing:
        return jsonify({"error": "Booking not found."}), 404

    is_admin = g.current_user.get("role") == "admin"
    if not is_admin and existing["user_id"] != g.current_user["_id"]:
        return jsonify({"error": "You do not have permission to cancel this booking."}), 403

    if existing.get("status") == "cancelled":
        return jsonify({"error": "Booking is already cancelled."}), 400
    if existing.get("status") == "completed":
        return jsonify({"error": "Completed stays cannot be cancelled."}), 400

    now = datetime.now(timezone.utc)
    db.bookings.update_one(
        {"_id": oid},
        {"$set": {"status": "cancelled", "cancelled_at": now, "updated_at": now}},
    )
    updated = db.bookings.find_one({"_id": oid})
    return jsonify({"message": "Booking cancelled successfully.", "booking": serialize_booking(updated)})


@bookings_bp.delete("/<booking_id>")
@token_required
def delete_booking(booking_id):
    oid = parse_object_id(booking_id)
    if not oid:
        return jsonify({"error": "Invalid booking ID."}), 400

    db = get_db()
    existing = db.bookings.find_one({"_id": oid})
    if not existing:
        return jsonify({"error": "Booking not found."}), 404

    is_admin = g.current_user.get("role") == "admin"
    if not is_admin and existing["user_id"] != g.current_user["_id"]:
        return jsonify({"error": "You do not have permission to delete this booking."}), 403

    db.bookings.delete_one({"_id": oid})
    return jsonify({"message": "Booking record deleted successfully."})
