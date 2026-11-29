"""Application settings loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Mode
    demo_mode: bool = False
    environment: str = "development"

    # API keys (optional)
    openaq_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    firms_api_key: str = ""
    osrm_base_url: str = "https://router.project-osrm.org"
    llm_provider: str = "gemini"  # "anthropic" | "gemini"

    # Security
    allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    max_body_size_bytes: int = 32 * 1024  # 32 KB

    # Rate limits
    rate_limit_general: str = "60/minute"
    rate_limit_llm: str = "10/minute"

    # SSRF allowlist (backend only calls these hosts)
    allowed_upstream_hosts: list[str] = [
        "air-quality-api.open-meteo.com",
        "api.open-meteo.com",
        "api.openaq.org",
        "firmsapi.modaps.eosdis.nasa.gov",
        "router.project-osrm.org",
        "api.openrouteservice.org",
    ]


settings = Settings()
