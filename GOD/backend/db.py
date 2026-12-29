"""MongoDB database connection, indexing, and collection helpers."""

import logging
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages a PyMongo database handle with an optional mongomock preview mode."""

    def __init__(self):
        self.client = None
        self.db = None
        self.storage_mode = "uninitialized"
        self.db_name = None

    def init_app(self, app):
        """Initialize the database connection from Flask app config."""
        self.db_name = app.config["MONGO_DB_NAME"]

        # Allow tests to inject a pre-built mongomock client directly.
        if app.config.get("USE_MONGOMOCK", False):
            import mongomock

            self.client = mongomock.MongoClient()
            self.db = self.client[self.db_name]
            self.storage_mode = "mock"
            self.ensure_indexes()
            logger.info("Using mongomock database '%s' (test mode).", self.db_name)
            return

        mongo_uri = app.config["MONGO_URI"]
        allow_fallback = app.config.get("ALLOW_IN_MEMORY_FALLBACK", True)

        try:
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2500)
            # Trigger an actual ping so connection failures surface immediately.
            client.admin.command("ping")
            self.client = client
            self.db = client[self.db_name]
            self.storage_mode = "mongodb"
            self.ensure_indexes()
            logger.info("Connected to MongoDB database '%s'.", self.db_name)
        except PyMongoError as exc:
            if not allow_fallback:
                logger.error("Failed to connect to MongoDB: %s", exc)
                raise

            import mongomock

            self.client = mongomock.MongoClient()
            self.db = self.client[self.db_name]
            self.storage_mode = "in-memory-preview"
            self.ensure_indexes()
            logger.warning(
                "MongoDB is not reachable at %s (%s). "
                "Running in in-memory preview mode (mongomock) so you can test immediately. "
                "Start MongoDB or set a MongoDB Atlas MONGO_URI in .env for persistent storage.",
                mongo_uri,
                exc.__class__.__name__,
            )

    def ensure_indexes(self):
        """Create indexes for performance and uniqueness."""
        self.db.users.create_index([("email", ASCENDING)], unique=True)
        self.db.rooms.create_index([("slug", ASCENDING)], unique=True)
        self.db.rooms.create_index([("city", ASCENDING)])
        self.db.rooms.create_index([("price_per_night", ASCENDING)])
        self.db.bookings.create_index([("booking_ref", ASCENDING)], unique=True)
        self.db.bookings.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        self.db.bookings.create_index([("room_id", ASCENDING), ("status", ASCENDING)])
        self.db.reviews.create_index([("room_id", ASCENDING), ("created_at", DESCENDING)])
        self.db.inquiries.create_index([("created_at", DESCENDING)])

    def get_db(self):
        if self.db is None:
            raise RuntimeError("Database has not been initialized. Call init_app first.")
        return self.db


db_manager = DatabaseManager()


def get_db():
    """Shortcut returning the active MongoDB database handle."""
    return db_manager.get_db()
