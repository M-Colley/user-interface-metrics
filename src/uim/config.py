"""
Settings for the UIM server and tools.

Values come from environment variables with the prefix ``UIM_`` or from a
``.env`` file in the working directory, for example ``UIM_PORT=9000``.
"""

import functools
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="UIM_", env_file=".env", extra="ignore")

    host: str = Field("127.0.0.1", description="Interface the server binds to")
    port: int = Field(8888, description="Port the server listens on")
    allowed_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:8888",
            "http://127.0.0.1:8888",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        description="Origins allowed to open WebSocket connections and call the API",
    )
    frontend_dir: Path | None = Field(
        None, description="Built frontend (frontend/dist) to serve at /; disabled if unset"
    )
    store_dir: Path | None = Field(
        None,
        description="Directory to persist inputs and results per session; nothing is stored if unset",
    )
    max_upload_bytes: int = Field(5 * 1024 * 1024, description="Maximum image size in bytes")
    max_concurrent_evaluations: int = Field(2, description="Evaluations that run at the same time")
    allow_private_urls: bool = Field(
        False, description="Allow capturing URLs that resolve to private or loopback addresses"
    )
    browser_channel: str | None = Field(
        None, description="Playwright browser channel, e.g. 'chrome' to use an installed Chrome"
    )
    capture_timeout_ms: int = Field(30_000, description="Page load timeout for URL capture")
    tooltip_probes: int = Field(
        10,
        description="Icon-only controls without a static tooltip that URL capture hovers to "
        "detect tooltips; 0 disables hovering",
    )
    warm_up: bool = Field(
        True, description="Load the OCR models in the background when the server starts"
    )


@functools.cache
def get_settings() -> Settings:
    return Settings()
