import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# How many characters of a commit /health reports, the same as `git rev-parse --short`.
SHORT_COMMIT = 7
_FULL_COMMIT = re.compile(r"[0-9a-f]{40}")

# How the server sends email: SMTP, or Resend's HTTPS API (docs/specs/resend-email.md).
EmailProvider = Literal["smtp", "resend"]


class Settings(BaseSettings):
    """Instance configuration, read from the environment with a `LIBRA_` prefix."""

    model_config = SettingsConfigDict(env_prefix="LIBRA_", env_file=".env")

    database_url: str = "sqlite:///./libra.db"
    app_name: str = "libra"

    library_dir: Path = Path("./library")

    web_dir: Path = Path(__file__).resolve().parent / "web"

    max_upload_bytes: int = 100 * 1024 * 1024

    max_cover_bytes: int = 10 * 1024 * 1024

    # Set by the run scripts, and by the release workflow through the
    # Dockerfile's build argument, to the short commit. Railway sets the full
    # one, which is cut to the short one. Empty everywhere else, including a
    # wheel built from a source tree with no repository, which is why nothing
    # may assume it is there.
    build: str = ""

    log_level: str = "INFO"
    # "json" writes one JSON object per line, for a log collector; the Docker image uses it.
    log_format: Literal["text", "json"] = "text"

    # A fastembed model name, and where fastembed keeps the files it downloads.
    embedding_model: str = "BAAI/bge-base-en-v1.5"
    model_cache_dir: Path = Path("./models")

    auto_upgrade_db: bool = True

    cors_origins: list[str] = []

    session_ttl_days: int = 14

    session_cookie_secure: bool = False

    # The header a trusted proxy puts the client's address in, such as `CF-Connecting-IP`.
    # Set it only behind that proxy: any client can send the header itself.
    client_ip_header: str | None = None

    # The value the proxy sends in `X-Libra-Proxy-Secret`. When set, a request without it is
    # refused, so nobody can go around the proxy.
    proxy_secret: str | None = None

    # Serve the API docs at /docs, /redoc and /openapi.json.
    api_docs: bool = False

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    smtp_starttls: bool = True
    # The timeout for Resend too.
    smtp_timeout_seconds: int = 30

    email_provider: EmailProvider = "smtp"
    resend_api_key: str | None = None
    resend_from: str | None = None

    kindle_max_attachment_bytes: int = 50 * 1024 * 1024

    @field_validator("build")
    @classmethod
    def _short_commit(cls, build: str) -> str:
        """A full commit hash cut to its short form; any other build name as it is."""
        return build[:SHORT_COMMIT] if _FULL_COMMIT.fullmatch(build) else build


@lru_cache
def get_settings() -> Settings:
    return Settings()
