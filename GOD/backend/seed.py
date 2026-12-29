"""Idempotent database seed script for Blissful Abodes.

Creates:
- Demo Admin account (admin@blissfulabodes.com / Admin@123)
- Demo Guest account (guest@blissfulabodes.com / Guest@123)
- 8 curated boutique hotel suites & villas across iconic Indian destinations
- Sample guest reviews and initial bookings
"""

from datetime import datetime, date, timedelta, timezone

from backend.auth import hash_password
from backend.db import get_db


SEED_ROOMS = [
    {
        "slug": "udaipur-lake-palace-suite",
        "title": "Maharani Lake-View Suite",
        "property_name": "The Pichola Heritage Sanctuary",
        "city": "Udaipur",
        "state": "Rajasthan",
        "room_type": "Suite",
        "price_per_night": 14500,
        "max_guests": 3,
        "bedrooms": 1,
        "size_sqft": 780,
        "short_description": "Carved sandstone jharokha alcoves opening directly to shimmering reflections across Lake Pichola.",
        "description": (
            "Perched along the quiet eastern shore of Lake Pichola, the Maharani Lake-View Suite pairs "
            "eighteenth-century Rajasthani plasterwork with calm, sunlit minimalism. Begin your mornings "
            "in the cushioned sandstone jharokha window seat over spiced chai, unwind in a deep terrazzo "
            "soaking tub, and watch the Aravalli hills turn amber from your private balcony."
        ),
        "amenities": [
            "Lake View",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Private Balcony",
            "Soaking Tub",
            "Airport Transfer",
            "Butler Service",
            "Air Conditioning",
        ],
        "image_url": "/images/room-lake-palace.jpg",
        "rating": 4.9,
        "review_count": 2,
        "featured": True,
        "is_available": True,
    },
    {
        "slug": "goa-arabian-ocean-suite",
        "title": "Saltwood Oceanfront Suite",
        "property_name": "Verve Shoreline Retreat",
        "city": "Goa",
        "state": "Goa",
        "room_type": "Suite",
        "price_per_night": 11800,
        "max_guests": 2,
        "bedrooms": 1,
        "size_sqft": 690,
        "short_description": "Breezy teak interiors and arched terrace doors framing uninterrupted Arabian Sea sunsets.",
        "description": (
            "Steps from a secluded golden cove in South Goa, the Saltwood Oceanfront Suite is designed "
            "for slow coastal living. Crisp organic linen drapery softens the afternoon sea breeze, "
            "while handcrafted terracotta ceramics, an outdoor rain shower, and a private sunset "
            "terrace create an effortless sanctuary by the water."
        ),
        "amenities": [
            "Ocean View",
            "Infinity Pool",
            "Private Terrace",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Outdoor Rain Shower",
            "Spa Access",
            "Air Conditioning",
        ],
        "image_url": "/images/room-ocean-suite.jpg",
        "rating": 4.9,
        "review_count": 1,
        "featured": True,
        "is_available": True,
    },
    {
        "slug": "kerala-emerald-backwater-villa",
        "title": "Lotus Backwater Pool Villa",
        "property_name": "Kaveri Stillwaters",
        "city": "Alleppey",
        "state": "Kerala",
        "room_type": "Villa",
        "price_per_night": 16200,
        "max_guests": 4,
        "bedrooms": 2,
        "size_sqft": 1240,
        "short_description": "A private dark-stone plunge pool pavilion nestled between coconut groves and mirror-calm canals.",
        "description": (
            "Arrive by traditional wooden canoe to this serene two-bedroom villa resting on the edge of "
            "Kerala's emerald backwaters. Featuring a pitched terracotta roof, deep teak verandas, "
            "a private temperature-controlled plunge pool, and curated Ayurvedic wellness rituals, "
            "every hour moves to the rhythm of the water."
        ),
        "amenities": [
            "Private Pool",
            "Backwater View",
            "Ayurvedic Spa",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Canoe Excursion",
            "Room Service",
            "Air Conditioning",
        ],
        "image_url": "/images/room-backwater-villa.jpg",
        "rating": 5.0,
        "review_count": 1,
        "featured": True,
        "is_available": True,
    },
    {
        "slug": "manali-cedar-mountain-chalet",
        "title": "Deodar Ridge Fireplace Chalet",
        "property_name": "Solang Alpine House",
        "city": "Manali",
        "state": "Himachal Pradesh",
        "room_type": "Chalet",
        "price_per_night": 10500,
        "max_guests": 4,
        "bedrooms": 2,
        "size_sqft": 920,
        "short_description": "Warm Himalayan cedar interiors with a crackling stone hearth and snow-peak glass walls.",
        "description": (
            "Tucked among old-growth deodar pines above the Beas valley, this handcrafted cedar chalet "
            "offers dramatic floor-to-ceiling views of snow-capped peaks. Gather beside the river-stone "
            "fireplace after a crisp morning trail walk, sip single-estate Kangra tea on the heated "
            "deck, and fall asleep under hand-loomed wool throws."
        ),
        "amenities": [
            "Mountain View",
            "Fireplace",
            "Heated Floors",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Guided Trekking",
            "Free Parking",
            "Tea Lounge",
        ],
        "image_url": "/images/room-mountain-chalet.jpg",
        "rating": 4.8,
        "review_count": 1,
        "featured": True,
        "is_available": True,
    },
    {
        "slug": "jaipur-courtyard-haveli-suite",
        "title": "Terracotta Courtyard Haveli",
        "property_name": "Amber Darbar Residence",
        "city": "Jaipur",
        "state": "Rajasthan",
        "room_type": "Haveli",
        "price_per_night": 9400,
        "max_guests": 2,
        "bedrooms": 1,
        "size_sqft": 640,
        "short_description": "Restored lime-plaster arches, hand-blocked linens, and bougainvillea courtyard light.",
        "description": (
            "Set inside a lovingly restored 19th-century courtyard mansion near the old pink city, "
            "this haveli suite balances heritage craft with quiet modern comfort. Patterned cement "
            "tiles stay cool underfoot, carved teak doors open to a sunlit fountain courtyard, and "
            "hand-printed Sanganer cotton linens frame a restful four-poster bed."
        ),
        "amenities": [
            "Courtyard View",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Heritage Tour",
            "Rooftop Dining",
            "Air Conditioning",
            "Room Service",
        ],
        "image_url": "/images/room-desert-haveli.jpg",
        "rating": 4.8,
        "review_count": 1,
        "featured": True,
        "is_available": True,
    },
    {
        "slug": "coorg-misty-coffee-cottage",
        "title": "Cloudline Coffee Estate Cottage",
        "property_name": "Kodagu Canopy Retreat",
        "city": "Coorg",
        "state": "Karnataka",
        "room_type": "Cottage",
        "price_per_night": 8600,
        "max_guests": 3,
        "bedrooms": 1,
        "size_sqft": 580,
        "short_description": "Wake inside misty rainforest canopies surrounded by shade-grown arabica plantations.",
        "description": (
            "Set high on a private 40-acre coffee estate in the Western Ghats, the Cloudline Cottage "
            "invites you to unplug in total serenity. Wide timber-framed windows dissolve the boundary "
            "between your earthy linen bedroom and the drifting hill mist, while fresh estate pour-over "
            "coffee and guided plantation walks are included with every stay."
        ),
        "amenities": [
            "Forest View",
            "Complimentary Breakfast",
            "Coffee Estate Walk",
            "High-Speed Wi-Fi",
            "Private Deck",
            "Free Parking",
            "Bonfire Evening",
        ],
        "image_url": "/images/room-coffee-estate.jpg",
        "rating": 4.9,
        "review_count": 1,
        "featured": True,
        "is_available": True,
    },
    {
        "slug": "goa-horizon-pool-penthouse",
        "title": "Horizon Infinity Penthouse",
        "property_name": "Verve Shoreline Retreat",
        "city": "Goa",
        "state": "Goa",
        "room_type": "Penthouse",
        "price_per_night": 22500,
        "max_guests": 6,
        "bedrooms": 3,
        "size_sqft": 1950,
        "short_description": "Expansive top-floor coastal residence with panoramic sea views and private infinity pool.",
        "description": (
            "Designed for milestone escapes and unhurried family gatherings, the Horizon Infinity "
            "Penthouse occupies the entire crown floor overlooking the Arabian Sea. Enjoy three "
            "ensuite bedrooms, an open dining pavilion, dedicated host service, and a sunlit "
            "infinity pool reserved exclusively for your party."
        ),
        "amenities": [
            "Ocean View",
            "Private Pool",
            "Butler Service",
            "Airport Transfer",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Kitchenette",
            "Air Conditioning",
        ],
        "image_url": "/images/hero-resort.jpg",
        "rating": 5.0,
        "review_count": 0,
        "featured": False,
        "is_available": True,
    },
    {
        "slug": "udaipur-garden-deluxe-room",
        "title": "Jasmine Garden Deluxe Room",
        "property_name": "The Pichola Heritage Sanctuary",
        "city": "Udaipur",
        "state": "Rajasthan",
        "room_type": "Deluxe Room",
        "price_per_night": 7900,
        "max_guests": 2,
        "bedrooms": 1,
        "size_sqft": 460,
        "short_description": "A serene ground-floor hideaway scented by night-blooming jasmine and courtyard palms.",
        "description": (
            "An intimate entry into heritage luxury, the Jasmine Garden Deluxe Room features lime-washed "
            "walls, artisanal brass lamps, and direct access to our shaded frangipani courtyard. "
            "Ideal for solo retreats or couples seeking timeless calm in the heart of Udaipur."
        ),
        "amenities": [
            "Courtyard View",
            "Complimentary Breakfast",
            "High-Speed Wi-Fi",
            "Air Conditioning",
            "Spa Access",
            "Room Service",
        ],
        "image_url": "/images/room-desert-haveli.jpg",
        "rating": 4.7,
        "review_count": 0,
        "featured": False,
        "is_available": True,
    },
]


def seed_database():
    """Populate initial data if collections are empty."""
    db = get_db()
    now = datetime.now(timezone.utc)

    # 1. Seed users (admin & guest demo accounts)
    admin = db.users.find_one({"email": "admin@blissfulabodes.com"})
    if not admin:
        admin_doc = {
            "name": "Meera Nair",
            "email": "admin@blissfulabodes.com",
            "phone": "+91 98200 11223",
            "password_hash": hash_password("Admin@123"),
            "role": "admin",
            "created_at": now,
        }
        admin_id = db.users.insert_one(admin_doc).inserted_id
        admin = db.users.find_one({"_id": admin_id})

    guest = db.users.find_one({"email": "guest@blissfulabodes.com"})
    if not guest:
        guest_doc = {
            "name": "Aarav Sharma",
            "email": "guest@blissfulabodes.com",
            "phone": "+91 98765 43210",
            "password_hash": hash_password("Guest@123"),
            "role": "guest",
            "created_at": now,
        }
        guest_id = db.users.insert_one(guest_doc).inserted_id
        guest = db.users.find_one({"_id": guest_id})

    # 2. Seed rooms
    if db.rooms.count_documents({}) == 0:
        for room_data in SEED_ROOMS:
            doc = dict(room_data)
            doc["created_at"] = now
            doc["updated_at"] = now
            db.rooms.insert_one(doc)

    # 3. Seed reviews (only if empty)
    if db.reviews.count_documents({}) == 0:
        sample_reviews = [
            (
                "udaipur-lake-palace-suite",
                "Ananya Verma",
                5,
                "Waking up to the stillness of Lake Pichola from the jharokha seat felt straight out of a painting. Impeccable hospitality.",
            ),
            (
                "udaipur-lake-palace-suite",
                "Rohan Kulkarni",
                5,
                "Warmest staff we have encountered anywhere in Rajasthan. The sunset chai service was unforgettable.",
            ),
            (
                "goa-arabian-ocean-suite",
                "Priya Menon",
                5,
                "Calm, uncrowded, and beautifully styled. Falling asleep to the waves right outside the terrace doors was pure bliss.",
            ),
            (
                "kerala-emerald-backwater-villa",
                "Vikram Desai",
                5,
                "Our private plunge pool facing the backwaters was extraordinary. The morning canoe ride was the highlight of our trip.",
            ),
            (
                "manali-cedar-mountain-chalet",
                "Neha Kapoor",
                5,
                "Cozy stone fireplace, crisp alpine air, and genuine care from the entire team. Cannot wait to return in winter.",
            ),
            (
                "jaipur-courtyard-haveli-suite",
                "Siddharth Rao",
                5,
                "A peaceful oasis in the middle of Jaipur. Every architectural detail feels deeply thoughtful and serene.",
            ),
            (
                "coorg-misty-coffee-cottage",
                "Kavya Iyer",
                5,
                "The aroma of rain and roasted coffee every morning was magical. Truly restorative from start to finish.",
            ),
        ]
        for slug, author, rating, comment in sample_reviews:
            room = db.rooms.find_one({"slug": slug})
            if room:
                db.reviews.insert_one(
                    {
                        "room_id": room["_id"],
                        "room_title": room["title"],
                        "user_id": guest["_id"],
                        "user_name": author,
                        "rating": rating,
                        "comment": comment,
                        "created_at": now - timedelta(days=5),
                    }
                )

    # 4. Seed sample bookings for demo guest so the dashboard is immediately alive
    if db.bookings.count_documents({}) == 0:
        udaipur = db.rooms.find_one({"slug": "udaipur-lake-palace-suite"})
        goa = db.rooms.find_one({"slug": "goa-arabian-ocean-suite"})
        coorg = db.rooms.find_one({"slug": "coorg-misty-coffee-cottage"})

        today = date.today()
        sample_bookings = []
        if udaipur:
            ci = today + timedelta(days=14)
            co = ci + timedelta(days=3)
            subtotal = udaipur["price_per_night"] * 3
            taxes = round(subtotal * 0.12, 2)
            sample_bookings.append(
                {
                    "booking_ref": "BA-2026-1042",
                    "user_id": guest["_id"],
                    "room_id": udaipur["_id"],
                    "room_title": udaipur["title"],
                    "property_name": udaipur["property_name"],
                    "room_city": udaipur["city"],
                    "room_image": udaipur["image_url"],
                    "guest_name": guest["name"],
                    "guest_email": guest["email"],
                    "guest_phone": guest["phone"],
                    "check_in": ci.isoformat(),
                    "check_out": co.isoformat(),
                    "nights": 3,
                    "guests": 2,
                    "price_per_night": udaipur["price_per_night"],
                    "subtotal": subtotal,
                    "taxes": taxes,
                    "total_price": round(subtotal + taxes, 2),
                    "special_requests": "Early check-in if available and a lake-facing sunset setup.",
                    "status": "confirmed",
                    "created_at": now - timedelta(days=3),
                    "updated_at": now - timedelta(days=2),
                }
            )
        if goa:
            ci = today + timedelta(days=35)
            co = ci + timedelta(days=2)
            subtotal = goa["price_per_night"] * 2
            taxes = round(subtotal * 0.12, 2)
            sample_bookings.append(
                {
                    "booking_ref": "BA-2026-1089",
                    "user_id": guest["_id"],
                    "room_id": goa["_id"],
                    "room_title": goa["title"],
                    "property_name": goa["property_name"],
                    "room_city": goa["city"],
                    "room_image": goa["image_url"],
                    "guest_name": guest["name"],
                    "guest_email": guest["email"],
                    "guest_phone": guest["phone"],
                    "check_in": ci.isoformat(),
                    "check_out": co.isoformat(),
                    "nights": 2,
                    "guests": 2,
                    "price_per_night": goa["price_per_night"],
                    "subtotal": subtotal,
                    "taxes": taxes,
                    "total_price": round(subtotal + taxes, 2),
                    "special_requests": "Airport pickup requested for evening arrival.",
                    "status": "pending",
                    "created_at": now - timedelta(days=1),
                    "updated_at": now - timedelta(days=1),
                }
            )
        if coorg:
            ci = today - timedelta(days=25)
            co = ci + timedelta(days=2)
            subtotal = coorg["price_per_night"] * 2
            taxes = round(subtotal * 0.12, 2)
            sample_bookings.append(
                {
                    "booking_ref": "BA-2026-0915",
                    "user_id": guest["_id"],
                    "room_id": coorg["_id"],
                    "room_title": coorg["title"],
                    "property_name": coorg["property_name"],
                    "room_city": coorg["city"],
                    "room_image": coorg["image_url"],
                    "guest_name": guest["name"],
                    "guest_email": guest["email"],
                    "guest_phone": guest["phone"],
                    "check_in": ci.isoformat(),
                    "check_out": co.isoformat(),
                    "nights": 2,
                    "guests": 2,
                    "price_per_night": coorg["price_per_night"],
                    "subtotal": subtotal,
                    "taxes": taxes,
                    "total_price": round(subtotal + taxes, 2),
                    "special_requests": "Morning estate coffee tour.",
                    "status": "completed",
                    "created_at": now - timedelta(days=40),
                    "updated_at": now - timedelta(days=23),
                }
            )

        if sample_bookings:
            db.bookings.insert_many(sample_bookings)


if __name__ == "__main__":
    from backend.app import create_app

    app = create_app(auto_seed=False)
    with app.app_context():
        seed_database()
        print("Blissful Abodes database seeded successfully!")
