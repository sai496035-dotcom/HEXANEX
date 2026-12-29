# Blissful Abodes — Hotel Booking System

A complete full-stack boutique hotel booking web application built with **HTML, CSS, JavaScript**, **Python (Flask)**, and **MongoDB**.

---

## Features

### Phase 1: Frontend (`frontend/`)
- **Home Page (`index.html`)** — Editorial hero section, live destination/date availability search bar, featured sanctuaries, hospitality pillars, guest reviews, newsletter signup, and concierge contact form.
- **Explore Stays (`rooms.html`)** — Browse all rooms & villas with keyword search, destination/type/guest/price filtering, sorting, and live date availability checks.
- **Room Details (`room-detail.html`)** — Full room showcase, amenities, transparent existing reservation dates, live price + 12% GST calculator, reservation form, and guest reviews (create/delete).
- **Authentication (`login.html`)** — Tabbed Sign In & Registration forms with validation and quick demo account autofill.
- **Dashboard (`dashboard.html`)** — Role-aware Guest & Admin console:
  - **Guests:** Stats overview, search/filter bookings, edit dates/guests/requests, cancel or delete bookings, update profile/password.
  - **Admins:** Global revenue & occupancy stats, manage all guest bookings & statuses, **full Rooms CRUD** (Create/Edit/Delete suites & villas), and view concierge inquiries/newsletter subscribers.
- **Responsive Design** — Optimized for desktop, tablet, and mobile viewports.

### Phase 2: Backend (`backend/`)
- **REST APIs** built with Flask Blueprints and CORS support.
- **Authentication & RBAC** using Werkzeug password hashing and HS256 JWT tokens.
- **MongoDB Integration** via PyMongo with unique & query indexes.
- **Full CRUD Operations** for Users (profile), Rooms, Bookings, Reviews, and Inquiries.
- **Validation & Safety** — Server-side price & GST calculation, date-range overlap prevention (`409 Conflict`), strict role assignment on registration, consistent JSON error handling.

### Phase 3: Integration & Testing (`tests/`)
- Automated `pytest` test suite covering auth, RBAC, rooms CRUD, bookings CRUD, overlap detection, pricing, reviews, inquiries, dashboard stats, and frontend page routes.

---

## Project Structure

```
EX -CR/
├── .env.example              # Environment variable template
├── .env                      # Local configuration (created for dev)
├── requirements.txt          # Python dependencies
├── README.md                 # Documentation & run instructions
├── backend/
│   ├── __init__.py
│   ├── config.py             # Loads environment variables & settings
│   ├── db.py                 # MongoDB connection manager & indexes
│   ├── auth.py               # Password hashing, JWT tokens & decorators
│   ├── validators.py         # Input validation & JSON serializers
│   ├── seed.py               # Idempotent seed data (demo users, rooms, reviews, bookings)
│   ├── app.py                # Flask app factory, API blueprints & static frontend serving
│   └── routes/
│       ├── __init__.py
│       ├── auth_routes.py        # /api/auth/*
│       ├── room_routes.py        # /api/rooms/*
│       ├── booking_routes.py     # /api/bookings/*
│       ├── review_routes.py      # /api/reviews/*
│       ├── dashboard_routes.py   # /api/dashboard/*
│       └── inquiry_routes.py     # /api/inquiries/*
├── frontend/
│   ├── index.html            # Home page
│   ├── rooms.html            # Room catalog & filters
│   ├── room-detail.html      # Room detail, booking form & reviews
│   ├── login.html            # Login & registration
│   ├── dashboard.html        # Guest & Admin dashboard (CRUD)
│   ├── css/style.css         # Responsive design system
│   ├── js/
│   │   ├── api.js            # Centralized REST API client
│   │   ├── auth.js           # Auth state, navbar sync, UI helpers & toasts
│   │   ├── main.js           # Home page interactivity
│   │   ├── rooms.js          # Catalog filtering & sorting
│   │   ├── room-detail.js    # Calculator, bookings & reviews
│   │   ├── login.js          # Login & registration handlers
│   │   └── dashboard.js      # Dashboard tabs, modals & CRUD actions
│   └── images/               # Curated local room & resort photography
└── tests/
    └── test_api.py           # Automated API integration tests
```

---

## Setup & Run Instructions (Windows PowerShell)

### 1. Activate the virtual environment & install dependencies

```powershell
# Create venv (if not already created)
python -m venv .venv

# Activate venv
.\.venv\Scripts\Activate.ps1

# Install Python packages
pip install -r requirements.txt
```

### 2. Configure MongoDB

You have two options:

- **Option A — Local MongoDB Community Server:**
  1. Install MongoDB Community Server and start the `mongod` service.
  2. Keep `MONGO_URI=mongodb://localhost:27017/blissful_abodes` in `.env`.
- **Option B — MongoDB Atlas (Cloud, Free Tier):**
  1. Create a free cluster on https://www.mongodb.com/atlas.
  2. Set `MONGO_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/blissful_abodes?retryWrites=true&w=majority` in `.env`.

> **Immediate Preview Mode:** When `ALLOW_IN_MEMORY_FALLBACK=true` in `.env` and no local MongoDB server is running yet, the app automatically falls back to `mongomock` (in-memory MongoDB-compatible engine) so you can run, explore, and test the entire application immediately. The dashboard displays a clear status badge indicating whether it is connected to **MongoDB** or running in **Preview Mode**. Set `ALLOW_IN_MEMORY_FALLBACK=false` for production.

### 3. Start the Application

```powershell
.\.venv\Scripts\python.exe backend\app.py
```

Open your browser at: **http://127.0.0.1:5000**

*(The database automatically seeds sample suites, reviews, bookings, and demo accounts on first startup.)*

---

## Demo Accounts

| Role  | Email                        | Password    | Capabilities                                         |
|-------|------------------------------|-------------|------------------------------------------------------|
| Guest | `guest@blissfulabodes.com`   | `Guest@123` | Browse, book, edit/cancel/delete own bookings, review |
| Admin | `admin@blissfulabodes.com`   | `Admin@123` | Everything above + Rooms CRUD, all bookings & inquiries |

---

## Running Automated Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```

---

## REST API Overview

| Method | Endpoint                          | Auth       | Description                              |
|--------|-----------------------------------|------------|------------------------------------------|
| GET    | `/api/health`                     | Public     | API health & active storage engine       |
| POST   | `/api/auth/register`              | Public     | Register new guest account               |
| POST   | `/api/auth/login`                 | Public     | Sign in and receive JWT token            |
| GET    | `/api/auth/me`                    | User       | Get current profile                      |
| PUT    | `/api/auth/me`                    | User       | Update name, phone, or password          |
| GET    | `/api/rooms`                      | Public     | Search, filter, sort & check dates       |
| GET    | `/api/rooms/<id>`                 | Public     | Single room details, reviews & bookings  |
| POST   | `/api/rooms`                      | Admin      | Create a new suite/villa                 |
| PUT    | `/api/rooms/<id>`                 | Admin      | Update a suite/villa                     |
| DELETE | `/api/rooms/<id>`                 | Admin      | Delete a suite/villa                     |
| GET    | `/api/bookings`                   | User/Admin | List own bookings (or all for admin)     |
| POST   | `/api/bookings`                   | User       | Create booking (server pricing & checks) |
| PUT    | `/api/bookings/<id>`              | Owner/Admin| Update dates, guests, requests or status |
| PATCH  | `/api/bookings/<id>/cancel`       | Owner/Admin| Cancel a booking                         |
| DELETE | `/api/bookings/<id>`              | Owner/Admin| Permanently delete a booking             |
| GET    | `/api/reviews`                    | Public     | List guest reviews                       |
| POST   | `/api/reviews`                    | User       | Post a room review & update rating       |
| DELETE | `/api/reviews/<id>`               | Owner/Admin| Delete a review                          |
| GET    | `/api/dashboard/stats`            | User/Admin | Role-specific dashboard metrics          |
| POST   | `/api/inquiries`                  | Public     | Submit newsletter signup or concierge note|
| GET    | `/api/inquiries`                  | Admin      | List all inquiries & subscribers         |
