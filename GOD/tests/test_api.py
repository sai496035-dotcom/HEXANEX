"""Automated pytest suite verifying all Blissful Abodes REST API endpoints,
authentication, RBAC, CRUD operations, overlap detection, pricing, and validation.
"""

import sys
from datetime import date, timedelta
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app


@pytest.fixture
def client():
    app = create_app(
        config_overrides={
            "TESTING": True,
            "USE_MONGOMOCK": True,
            "MONGO_DB_NAME": "blissful_abodes_test",
            "SECRET_KEY": "test-secret-key-for-pytest",
        },
        auto_seed=True,
    )
    with app.test_client() as test_client:
        yield test_client


def _auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def _login(client, email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()["token"], resp.get_json()["user"]


def test_health_check(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["storage_mode"] == "mock"


def test_frontend_pages_served(client):
    for route in ["/", "/rooms", "/room", "/login", "/dashboard"]:
        resp = client.get(route)
        assert resp.status_code == 200
        assert b"Blissful Abodes" in resp.data


def test_register_login_profile_flow(client):
    # Register new guest
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Diya Sen",
            "email": "diya@example.com",
            "password": "Password123",
            "phone": "+91 98111 22334",
            "role": "admin",  # Should be ignored!
        },
    )
    assert reg.status_code == 201
    body = reg.get_json()
    assert body["user"]["role"] == "guest"
    token = body["token"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Diya Again", "email": "diya@example.com", "password": "Password123"},
    )
    assert dup.status_code == 409

    # Profile read & update
    me = client.get("/api/auth/me", headers=_auth_header(token))
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "diya@example.com"

    upd = client.put(
        "/api/auth/me",
        headers=_auth_header(token),
        json={"name": "Diya Sharma", "phone": "+91 99999 88888"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["user"]["name"] == "Diya Sharma"

    # Bad login rejected
    bad = client.post("/api/auth/login", json={"email": "diya@example.com", "password": "wrong"})
    assert bad.status_code == 401


def test_rooms_list_filter_and_admin_crud(client):
    # Public list & filter
    res = client.get("/api/rooms?city=Udaipur")
    assert res.status_code == 200
    assert res.get_json()["count"] >= 1
    assert all(r["city"] == "Udaipur" for r in res.get_json()["rooms"])

    # Guest cannot create room
    guest_token, _ = _login(client, "guest@blissfulabodes.com", "Guest@123")
    forbidden = client.post("/api/rooms", headers=_auth_header(guest_token), json={"title": "Nope"})
    assert forbidden.status_code == 403

    # Admin can create, update, delete room
    admin_token, _ = _login(client, "admin@blissfulabodes.com", "Admin@123")
    new_room = client.post(
        "/api/rooms",
        headers=_auth_header(admin_token),
        json={
            "title": "Rishikesh Riverfront Pavilion",
            "property_name": "Ganga Serenity House",
            "city": "Rishikesh",
            "state": "Uttarakhand",
            "room_type": "Villa",
            "price_per_night": 12000,
            "max_guests": 3,
            "bedrooms": 1,
            "size_sqft": 740,
            "description": "Peaceful riverside pavilion steps from meditation decks and forested Himalayan foothills.",
            "amenities": ["River View", "Yoga Deck", "Wi-Fi"],
            "featured": False,
        },
    )
    assert new_room.status_code == 201
    room_id = new_room.get_json()["room"]["id"]

    # Update
    upd = client.put(
        f"/api/rooms/{room_id}",
        headers=_auth_header(admin_token),
        json={"price_per_night": 13500},
    )
    assert upd.status_code == 200
    assert upd.get_json()["room"]["price_per_night"] == 13500

    # Delete
    dele = client.delete(f"/api/rooms/{room_id}", headers=_auth_header(admin_token))
    assert dele.status_code == 200

    # Deleted room returns 404
    missing = client.get(f"/api/rooms/{room_id}")
    assert missing.status_code == 404


def test_booking_crud_pricing_and_overlap_prevention(client):
    guest_token, _ = _login(client, "guest@blissfulabodes.com", "Guest@123")
    rooms = client.get("/api/rooms?city=Jaipur").get_json()["rooms"]
    room = rooms[0]

    ci = (date.today() + timedelta(days=60)).isoformat()
    co = (date.today() + timedelta(days=63)).isoformat()

    # Create booking (also verify server ignores tampered client total_price)
    create = client.post(
        "/api/bookings",
        headers=_auth_header(guest_token),
        json={
            "room_id": room["id"],
            "check_in": ci,
            "check_out": co,
            "guests": 2,
            "total_price": 1,
            "special_requests": "Quiet courtyard wing please.",
        },
    )
    assert create.status_code == 201
    booking = create.get_json()["booking"]
    expected_subtotal = room["price_per_night"] * 3
    expected_total = round(expected_subtotal * 1.12, 2)
    assert booking["total_price"] == expected_total
    booking_id = booking["id"]

    # Overlapping booking must be rejected with 409
    overlap = client.post(
        "/api/bookings",
        headers=_auth_header(guest_token),
        json={
            "room_id": room["id"],
            "check_in": (date.today() + timedelta(days=61)).isoformat(),
            "check_out": (date.today() + timedelta(days=64)).isoformat(),
            "guests": 2,
        },
    )
    assert overlap.status_code == 409

    # Room availability filter flags room unavailable for overlapping dates
    avail = client.get(f"/api/rooms?city=Jaipur&check_in={ci}&check_out={co}").get_json()["rooms"]
    assert avail[0]["available_for_dates"] is False

    # Update booking (extend by 1 night)
    new_co = (date.today() + timedelta(days=64)).isoformat()
    upd = client.put(
        f"/api/bookings/{booking_id}",
        headers=_auth_header(guest_token),
        json={"check_out": new_co},
    )
    assert upd.status_code == 200
    assert upd.get_json()["booking"]["nights"] == 4

    # Cancel booking
    cancel = client.patch(f"/api/bookings/{booking_id}/cancel", headers=_auth_header(guest_token))
    assert cancel.status_code == 200
    assert cancel.get_json()["booking"]["status"] == "cancelled"

    # Delete booking
    dele = client.delete(f"/api/bookings/{booking_id}", headers=_auth_header(guest_token))
    assert dele.status_code == 200


def test_reviews_inquiries_and_dashboard_stats(client):
    guest_token, _ = _login(client, "guest@blissfulabodes.com", "Guest@123")
    admin_token, _ = _login(client, "admin@blissfulabodes.com", "Admin@123")

    room = client.get("/api/rooms?city=Coorg").get_json()["rooms"][0]

    rev = client.post(
        "/api/reviews",
        headers=_auth_header(guest_token),
        json={"room_id": room["id"], "rating": 4, "comment": "Lovely misty morning coffee walks!"},
    )
    assert rev.status_code == 201
    rev_id = rev.get_json()["review"]["id"]

    # Delete own review
    del_rev = client.delete(f"/api/reviews/{rev_id}", headers=_auth_header(guest_token))
    assert del_rev.status_code == 200

    # Inquiry submission
    inq = client.post(
        "/api/inquiries",
        json={"type": "contact", "name": "Ravi", "email": "ravi@example.com", "message": "Planning an anniversary trip."},
    )
    assert inq.status_code == 201

    # Admin reads inquiries
    inqs = client.get("/api/inquiries", headers=_auth_header(admin_token))
    assert inqs.status_code == 200
    assert inqs.get_json()["count"] == 1

    # Dashboard stats for guest & admin
    g_stats = client.get("/api/dashboard/stats", headers=_auth_header(guest_token))
    assert g_stats.status_code == 200
    assert g_stats.get_json()["role"] == "guest"

    a_stats = client.get("/api/dashboard/stats", headers=_auth_header(admin_token))
    assert a_stats.status_code == 200
    assert a_stats.get_json()["role"] == "admin"
    assert a_stats.get_json()["stats"]["total_rooms"] == 8
