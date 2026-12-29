"""Input validation and serialization helpers."""

import re
from datetime import datetime, date
from bson import ObjectId
from bson.errors import InvalidId

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[+]?[\d\s\-()]{7,20}$")

VALID_ROOM_TYPES = {"Suite", "Villa", "Haveli", "Chalet", "Cottage", "Deluxe Room", "Penthouse"}
VALID_BOOKING_STATUSES = {"pending", "confirmed", "checked_in", "completed", "cancelled"}


def parse_object_id(value):
    """Return a valid ObjectId or None."""
    if isinstance(value, ObjectId):
        return value
    if not value or not isinstance(value, str):
        return None
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def clean_str(value, max_len=500):
    """Trim string input and cap its length."""
    if value is None:
        return ""
    return str(value).strip()[:max_len]


def is_valid_email(email):
    return bool(email and EMAIL_REGEX.match(email))


def is_valid_phone(phone):
    if not phone:
        return True  # optional field
    return bool(PHONE_REGEX.match(phone))


def parse_iso_date(value):
    """Parse YYYY-MM-DD into a datetime.date object, or return None."""
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def validate_date_range(check_in_str, check_out_str, max_nights=30, require_future=True):
    """Validate check-in / check-out date strings and return (check_in, check_out, nights, error)."""
    check_in = parse_iso_date(check_in_str)
    check_out = parse_iso_date(check_out_str)

    if not check_in or not check_out:
        return None, None, 0, "Please provide valid check-in and check-out dates (YYYY-MM-DD)."

    if require_future and check_in < date.today():
        return None, None, 0, "Check-in date cannot be in the past."

    if check_out <= check_in:
        return None, None, 0, "Check-out date must be after check-in date."

    nights = (check_out - check_in).days
    if nights > max_nights:
        return None, None, 0, f"Stays are limited to a maximum of {max_nights} nights online."

    return check_in, check_out, nights, None


def slugify(text):
    """Create a URL-friendly slug."""
    s = clean_str(text, 120).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "abode"


def validate_room_payload(data, partial=False):
    """Validate room creation/update payload. Returns (cleaned_dict, error_message)."""
    cleaned = {}

    if not partial or "title" in data:
        title = clean_str(data.get("title"), 100)
        if len(title) < 3:
            return None, "Room title must be at least 3 characters."
        cleaned["title"] = title

    if not partial or "property_name" in data:
        prop = clean_str(data.get("property_name"), 100)
        if len(prop) < 2:
            return None, "Property name is required."
        cleaned["property_name"] = prop

    if not partial or "city" in data:
        city = clean_str(data.get("city"), 60)
        if len(city) < 2:
            return None, "City is required."
        cleaned["city"] = city

    if not partial or "state" in data:
        cleaned["state"] = clean_str(data.get("state"), 60) or "India"

    if not partial or "room_type" in data:
        room_type = clean_str(data.get("room_type"), 40)
        if room_type not in VALID_ROOM_TYPES:
            return None, f"Room type must be one of: {', '.join(sorted(VALID_ROOM_TYPES))}."
        cleaned["room_type"] = room_type

    if not partial or "price_per_night" in data:
        try:
            price = float(data.get("price_per_night"))
            if price < 500 or price > 500000:
                return None, "Price per night must be between ₹500 and ₹500,000."
            cleaned["price_per_night"] = round(price, 2)
        except (TypeError, ValueError):
            return None, "Price per night must be a valid number."

    if not partial or "max_guests" in data:
        try:
            guests = int(data.get("max_guests"))
            if guests < 1 or guests > 12:
                return None, "Maximum guests must be between 1 and 12."
            cleaned["max_guests"] = guests
        except (TypeError, ValueError):
            return None, "Maximum guests must be an integer."

    if not partial or "bedrooms" in data:
        try:
            bedrooms = int(data.get("bedrooms", 1))
            if bedrooms < 1 or bedrooms > 8:
                return None, "Bedrooms must be between 1 and 8."
            cleaned["bedrooms"] = bedrooms
        except (TypeError, ValueError):
            return None, "Bedrooms must be an integer."

    if not partial or "size_sqft" in data:
        try:
            sqft = int(data.get("size_sqft", 450))
            if sqft < 150 or sqft > 15000:
                return None, "Room size must be between 150 and 15,000 sq ft."
            cleaned["size_sqft"] = sqft
        except (TypeError, ValueError):
            return None, "Room size must be an integer."

    if not partial or "description" in data:
        desc = clean_str(data.get("description"), 1500)
        if len(desc) < 20:
            return None, "Description must be at least 20 characters."
        cleaned["description"] = desc

    if "short_description" in data or not partial:
        short_desc = clean_str(data.get("short_description"), 220)
        if not short_desc and "description" in cleaned:
            short_desc = cleaned["description"][:140].rstrip() + "..."
        cleaned["short_description"] = short_desc

    if "amenities" in data or not partial:
        raw_amenities = data.get("amenities", [])
        if isinstance(raw_amenities, str):
            amenities = [a.strip() for a in raw_amenities.split(",") if a.strip()]
        elif isinstance(raw_amenities, list):
            amenities = [clean_str(a, 50) for a in raw_amenities if clean_str(a, 50)]
        else:
            amenities = []
        cleaned["amenities"] = amenities[:15]

    if "image_url" in data or not partial:
        img = clean_str(data.get("image_url"), 300)
        if not img:
            img = "/images/room-ocean-suite.jpg"
        elif not (img.startswith("/") or img.startswith("http://") or img.startswith("https://")):
            return None, "Image URL must start with '/', 'http://', or 'https://'."
        cleaned["image_url"] = img

    if "featured" in data or not partial:
        cleaned["featured"] = bool(data.get("featured", False))

    if "is_available" in data or not partial:
        cleaned["is_available"] = bool(data.get("is_available", True))

    return cleaned, None


def serialize_room(doc):
    """Convert a MongoDB room document to a JSON-safe dictionary."""
    return {
        "id": str(doc["_id"]),
        "slug": doc.get("slug", ""),
        "title": doc.get("title", ""),
        "property_name": doc.get("property_name", ""),
        "city": doc.get("city", ""),
        "state": doc.get("state", ""),
        "room_type": doc.get("room_type", "Suite"),
        "price_per_night": float(doc.get("price_per_night", 0)),
        "max_guests": int(doc.get("max_guests", 2)),
        "bedrooms": int(doc.get("bedrooms", 1)),
        "size_sqft": int(doc.get("size_sqft", 450)),
        "short_description": doc.get("short_description", ""),
        "description": doc.get("description", ""),
        "amenities": doc.get("amenities", []),
        "image_url": doc.get("image_url", "/images/room-ocean-suite.jpg"),
        "rating": round(float(doc.get("rating", 4.8)), 1),
        "review_count": int(doc.get("review_count", 0)),
        "featured": bool(doc.get("featured", False)),
        "is_available": bool(doc.get("is_available", True)),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }


def serialize_booking(doc):
    """Convert a MongoDB booking document to a JSON-safe dictionary."""
    return {
        "id": str(doc["_id"]),
        "booking_ref": doc.get("booking_ref", ""),
        "user_id": str(doc.get("user_id", "")),
        "room_id": str(doc.get("room_id", "")),
        "room_title": doc.get("room_title", ""),
        "property_name": doc.get("property_name", ""),
        "room_city": doc.get("room_city", ""),
        "room_image": doc.get("room_image", "/images/room-ocean-suite.jpg"),
        "guest_name": doc.get("guest_name", ""),
        "guest_email": doc.get("guest_email", ""),
        "guest_phone": doc.get("guest_phone", ""),
        "check_in": doc.get("check_in", ""),
        "check_out": doc.get("check_out", ""),
        "nights": int(doc.get("nights", 1)),
        "guests": int(doc.get("guests", 1)),
        "price_per_night": float(doc.get("price_per_night", 0)),
        "subtotal": float(doc.get("subtotal", 0)),
        "taxes": float(doc.get("taxes", 0)),
        "total_price": float(doc.get("total_price", 0)),
        "special_requests": doc.get("special_requests", ""),
        "status": doc.get("status", "confirmed"),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
        "updated_at": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
    }


def serialize_review(doc):
    """Convert a MongoDB review document to a JSON-safe dictionary."""
    return {
        "id": str(doc["_id"]),
        "room_id": str(doc.get("room_id", "")),
        "room_title": doc.get("room_title", ""),
        "user_id": str(doc.get("user_id", "")),
        "user_name": doc.get("user_name", "Guest"),
        "rating": int(doc.get("rating", 5)),
        "comment": doc.get("comment", ""),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }
