"""Environment-driven configuration for DarkGuard AI."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _parse_origins(value: str | None) -> list[str]:
    if not value:
        return [
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5500",
            "http://127.0.0.1:5500",
        ]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str = "DarkGuard AI"
    version: str = "1.0.0"
    host: str = field(default_factory=lambda: os.getenv("DARKGUARD_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("DARKGUARD_PORT", "8000")))
    env: str = field(default_factory=lambda: os.getenv("DARKGUARD_ENV", "development"))
    log_level: str = field(default_factory=lambda: os.getenv("DARKGUARD_LOG_LEVEL", "info"))
    db_path: str = field(
        default_factory=lambda: os.getenv(
            "DARKGUARD_DB_PATH", str(ROOT_DIR / "data" / "darkguard.db")
        )
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _parse_origins(os.getenv("DARKGUARD_CORS_ORIGINS"))
    )
    fetch_timeout: float = field(
        default_factory=lambda: float(os.getenv("DARKGUARD_FETCH_TIMEOUT", "10"))
    )
    max_html_bytes: int = field(
        default_factory=lambda: int(os.getenv("DARKGUARD_MAX_HTML_BYTES", str(2 * 1024 * 1024)))
    )
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
    )
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", "").strip())
    openai_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    )
    allow_client_api_keys: bool = field(
        default_factory=lambda: _parse_bool(
            os.getenv("DARKGUARD_ALLOW_CLIENT_API_KEYS"), default=True
        )
    )
    frontend_dir: Path = ROOT_DIR / "frontend"
    assets_dir: Path = ROOT_DIR / "assets"


settings = Settings()
