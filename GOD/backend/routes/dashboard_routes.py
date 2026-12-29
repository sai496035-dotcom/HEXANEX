"""Dashboard statistics & overview API routes for guests and admins."""

from datetime import date
from flask import Blueprint, g, jsonify
from pymongo import ASCENDING, DESCENDING

from backend.auth import token_required
from backend.db import db_manager, get_db
from backend.validators import serialize_booking

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/stats")
@token_required
def get_stats():
    db = get_db()
    user = g.current_user
    is_admin = user.get("role") == "admin"
    today_iso = date.today().isoformat()

    if is_admin:
        all_bookings = list(db.bookings.find({}))
        status_counts = {}
        revenue = 0.0
        for b in all_bookings:
            st = b.get("status", "confirmed")
            status_counts[st] = status_counts.get(st, 0) + 1
            if st in ("confirmed", "checked_in", "completed"):
                revenue += float(b.get("total_price", 0))

        recent_bookings = [
            serialize_booking(b)
            for b in db.bookings.find({}).sort("created_at", DESCENDING).limit(6)
        ]

        return jsonify(
            {
                "role": "admin",
                "storage_mode": db_manager.storage_mode,
                "stats": {
                    "total_rooms": db.rooms.count_documents({}),
                    "available_rooms": db.rooms.count_documents({"is_available": True}),
                    "total_bookings": len(all_bookings),
                    "total_guests": db.users.count_documents({"role": "guest"}),
                    "confirmed_revenue": round(revenue, 2),
                    "pending_bookings": status_counts.get("pending", 0),
                    "upcoming_bookings": db.bookings.count_documents(
                        {
                            "status": {"$in": ["pending", "confirmed"]},
                            "check_in": {"$gte": today_iso},
                        }
                    ),
                    "total_inquiries": db.inquiries.count_documents({}),
                    "status_breakdown": status_counts,
                },
                "recent_bookings": recent_bookings,
            }
        )

    # Guest dashboard summary
    user_bookings = list(db.bookings.find({"user_id": user["_id"]}).sort("check_in", ASCENDING))
    total_spent = sum(
        float(b.get("total_price", 0))
        for b in user_bookings
        if b.get("status") in ("confirmed", "checked_in", "completed")
    )
    upcoming = [
        b
        for b in user_bookings
        if b.get("status") in ("pending", "confirmed", "checked_in")
        and b.get("check_out", "") >= today_iso
    ]
    completed = [b for b in user_bookings if b.get("status") == "completed"]
    cancelled = [b for b in user_bookings if b.get("status") == "cancelled"]

    return jsonify(
        {
            "role": "guest",
            "storage_mode": db_manager.storage_mode,
            "stats": {
                "total_bookings": len(user_bookings),
                "upcoming_stays": len(upcoming),
                "completed_stays": len(completed),
                "cancelled_stays": len(cancelled),
                "total_spent": round(total_spent, 2),
            },
            "next_stay": serialize_booking(upcoming[0]) if upcoming else None,
        }
    )
