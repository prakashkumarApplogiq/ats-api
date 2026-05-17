from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


_REPO_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    # Load `.env` from repo root even if the server
    # is started from a different working directory.
    model_config = SettingsConfigDict(
        env_prefix="ATS_",
        env_file=str(_ENV_FILE),
        extra="ignore",
    )

    env: str = "local"
    app_name: str = "HireQ - Application Tracking system API"
    api_v1_prefix: str = "/api/v1"

    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Optional regex for `Access-Control-Allow-Origin` (e.g. LAN IPs). When set to
    # an empty string in env (`ATS_CORS_ALLOW_ORIGIN_REGEX=`), auto LAN regex is
    # disabled for `env=local`. See `cors_allow_origin_regex_effective()`.
    cors_allow_origin_regex: str | None = None

    # Default DB URL. If `DATABASE_URL` is present (common convention),
    # we will prefer it at runtime via `database_url_effective()`.
    database_url: str = "sqlite:///./ats.db"

    jwt_secret: str = "change-me"
    # Default session length: 24 hours
    access_token_minutes: int = 24 * 60
    # Keep refresh token aligned with session length by default
    refresh_token_days: int = 1
    download_token_minutes: int = 5
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    gemini_timeout_seconds: int = 20

    password_min_length: int = 8
    lockout_max_attempts: int = 5
    lockout_minutes: int = 15

    def cors_origins_list(self) -> list[str]:
        return [x.strip() for x in self.allowed_origins.split(",") if x.strip()]

    def cors_allow_origin_regex_effective(self) -> str | None:
        """Origin regex for Starlette CORS; in local env allows common LAN hosts on ports 3000/5173."""
        if self.cors_allow_origin_regex is not None:
            stripped = self.cors_allow_origin_regex.strip()
            return stripped or None
        if self.env == "local":
            return (
                r"^http://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|"
                r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
                r"172\.(1[6-9]|2[0-9]|3[0-1])\.\d{1,3}\.\d{1,3})(:3000|:5173)$"
            )
        return None

    def database_url_effective(self) -> str:
        import os

        return os.getenv("DATABASE_URL") or self.database_url


settings = Settings()

