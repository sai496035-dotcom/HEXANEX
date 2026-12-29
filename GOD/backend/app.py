"""Blissful Abodes - Main Flask Application Factory & Entry Point."""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure project root is on sys.path when invoked as `python backend/app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from backend.config import Config
from backend.db import db_manager
from backend.routes.auth_routes import auth_bp
from backend.routes.booking_routes import bookings_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.inquiry_routes import inquiries_bp
from backend.routes.review_routes import reviews_bp
from backend.routes.room_routes import rooms_bp
from backend.seed import seed_database


def create_app(config_overrides=None, auto_seed=True):
    """Create and configure the Blissful Abodes Flask application."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    frontend_dir = str(Config.FRONTEND_DIR)
    app = Flask(__name__, static_folder=frontend_dir, static_url_path="")
    app.config.from_object(Config)

    if config_overrides:
        app.config.update(config_overrides)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize MongoDB (or mongomock fallback when configured)
    db_manager.init_app(app)

    if auto_seed:
        with app.app_context():
            seed_database()

    # Register REST API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(rooms_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(inquiries_bp)

    # Health check endpoint
    @app.get("/api/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "app": "Blissful Abodes API",
                "storage_mode": db_manager.storage_mode,
                "database": db_manager.db_name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    # Frontend page routes
    @app.get("/")
    def serve_index():
        return send_from_directory(frontend_dir, "index.html")

    @app.get("/rooms")
    def serve_rooms():
        return send_from_directory(frontend_dir, "rooms.html")

    @app.get("/room")
    def serve_room_detail():
        return send_from_directory(frontend_dir, "room-detail.html")

    @app.get("/login")
    def serve_login():
        return send_from_directory(frontend_dir, "login.html")

    @app.get("/dashboard")
    def serve_dashboard():
        return send_from_directory(frontend_dir, "dashboard.html")

    # Consistent JSON error handlers for API routes
    @app.errorhandler(HTTPException)
    def handle_http_exception(exc):
        return jsonify({"error": exc.description or exc.name}), exc.code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc):
        app.logger.exception("Unhandled server error: %s", exc)
        return jsonify({"error": "An unexpected server error occurred. Please try again."}), 500

    return app


if __name__ == "__main__":
    application = create_app()
    port = application.config.get("PORT", 5000)
    print(f"\n  Blissful Abodes is running at http://127.0.0.1:{port}")
    print(f"  Storage engine: {db_manager.storage_mode} (db: {db_manager.db_name})\n")
    application.run(host="0.0.0.0", port=port, debug=application.config.get("DEBUG", True))
