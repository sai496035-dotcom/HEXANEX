"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Centralized configuration for Blissful Abodes."""

    BASE_DIR = BASE_DIR
    FRONTEND_DIR = BASE_DIR / "frontend"

    SECRET_KEY = os.getenv("SECRET_KEY", "blissful-abodes-dev-secret-key")
    JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "24"))
    DEBUG = os.getenv("FLASK_DEBUG", "true").lower() in ("1", "true", "yes")
    PORT = int(os.getenv("PORT", "5000"))

    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/blissful_abodes")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "blissful_abodes")
    ALLOW_IN_MEMORY_FALLBACK = os.getenv("ALLOW_IN_MEMORY_FALLBACK", "true").lower() in (
        "1",
        "true",
        "yes",
    )

    TAX_RATE = 0.12  # 12% hospitality GST
    MAX_STAY_NIGHTS = 30
