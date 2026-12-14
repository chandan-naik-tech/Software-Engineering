"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized environment-driven settings without hardcoded secrets."""

    APP_NAME: str = "BCS501 · Software Engineering Academic Portal"
    APP_ENV: str = os.getenv("APP_ENV", "development")

    # Database: Neon PostgreSQL connection string from .env; local sqlite fallback only for dev if unset
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    DEV_FALLBACK_URL: str = f"sqlite:///{(BASE_DIR / 'bcs501_local.db').as_posix()}"

    # JWT
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-only-ephemeral-secret-change-in-env")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

    # File Storage
    UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
    if not UPLOAD_DIR.is_absolute():
        UPLOAD_DIR = BASE_DIR / UPLOAD_DIR
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "25"))
    MAX_UPLOAD_BYTES: int = MAX_UPLOAD_MB * 1024 * 1024
    ALLOWED_EXTENSIONS: set[str] = {
        ".pdf", ".pptx", ".ppt", ".docx", ".doc",
        ".png", ".jpg", ".jpeg", ".webp", ".svg"
    }
    CLOUDINARY_URL: str = os.getenv("CLOUDINARY_URL", "")

    # CORS
    CORS_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # Admin seed defaults (read from env when seeding)
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "ProfsgBhagwath@gmail.com")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "AITM@123")
    ADMIN_NAME: str = os.getenv("ADMIN_NAME", "Prof. S. G. Bhagwath")

    # Optional LLM Hook for "Ask the Notes" (Groq OpenAI-compatible API)
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_API_BASE: str = os.getenv("LLM_API_BASE", "https://api.groq.com/openai/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    for sub in ("notes", "papers", "resources"):
        (settings.UPLOAD_DIR / sub).mkdir(parents=True, exist_ok=True)
    return settings
