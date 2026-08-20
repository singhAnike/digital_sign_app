"""
Central application configuration.

All configurable values are read from environment variables (see .env.example
at the project root). Nothing here should contain secrets - only defaults
that are safe for local development.
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- General ---
    APP_NAME: str = "Digital Signature App"
    ENVIRONMENT: Literal["development", "production", "test"] = "development"
    API_PREFIX: str = "/api"

    # --- Database ---
    # SQLite for local dev. Swap for a postgresql+psycopg:// URL in production;
    # SQLAlchemy models are written to be dialect-agnostic.
    DATABASE_URL: str = f"sqlite:///{PROJECT_ROOT / 'storage' / 'app.db'}"

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # --- Storage ---
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    STORAGE_ROOT: str = str(PROJECT_ROOT / "storage")
    MAX_UPLOAD_SIZE_MB: int = 25

    # --- Signing provider ---
    # "local"  -> LocalCertificateSigningProvider (pyHanko + dev certificate)
    # "esign"  -> future CCA-empanelled Indian eSign provider (not implemented yet)
    SIGNING_PROVIDER: Literal["local", "esign"] = "local"

    DEV_CERT_PATH: str = str(PROJECT_ROOT / "certificates" / "development-cert.pem")
    DEV_KEY_PATH: str = str(PROJECT_ROOT / "certificates" / "development-key.pem")
    DEV_KEY_PASSPHRASE: str | None = None

    # --- Sharing ---
    SHARE_LINK_BASE_URL: str = "http://localhost:5173/shared"
    SHARE_LINK_EXPIRY_HOURS: int = 72

    # --- Security ---
    SECRET_KEY: str = "dev-only-change-me-in-production"
    ALLOWED_UPLOAD_EXTENSIONS: list[str] = [".pdf"]
    ALLOWED_UPLOAD_MIME_TYPES: list[str] = ["application/pdf"]


settings = Settings()

# Ensure local storage directories always exist in dev.
for sub in ("original", "signed", "temp"):
    Path(settings.STORAGE_ROOT, sub).mkdir(parents=True, exist_ok=True)
Path(settings.DATABASE_URL.replace("sqlite:///", "")).parent.mkdir(
    parents=True, exist_ok=True
) if settings.DATABASE_URL.startswith("sqlite") else None
