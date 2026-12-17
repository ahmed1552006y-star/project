"""Application configuration for Bite Basket."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("BITEBASKET_SECRET", "dev-secret-change-me-in-production")
    DATABASE = os.path.join(BASE_DIR, "instance", "bitebasket.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    OUTBOX_DIR = os.path.join(BASE_DIR, "outbox")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024          # 2 MB photo limit
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
    CURRENCY = "EGP"
    MAX_ITEM_QUANTITY = 50
    RESET_TOKEN_MAX_AGE = 3600                    # seconds
    CSRF_ENABLED = True
    # Demo mode: the "verification e-mail" link is also shown on screen so the
    # reset-password flow can be demonstrated without a real mail server.
    DEMO_MODE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
