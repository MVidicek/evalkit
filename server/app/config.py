"""Server configuration."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "EvalKit"
    database_url: str = Field(
        default="sqlite+aiosqlite:///./evalkit.db",
        alias="DATABASE_URL",
    )
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    data_dir: Path = Path(".evalkit/data")

    model_config = {"env_prefix": "EVALKIT_", "env_file": ".env"}


settings = Settings()
