from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

KEYWORDS = [
    "CTV",
    "Connected TV",
    "Smart TV OS",
    "FAST channels",
    "AVOD",
    "TV advertising",
    "retail media networks",
    "programmatic CTV",
    "OEM monetization",
    "ACR data",
    "Roku",
    "Amazon Fire TV",
    "Google TV",
    "Samsung Ads",
    "LG Ad Solutions",
    "VIZIO",
    "Walmart Connect",
    "The Trade Desk",
    "Magnite",
    "Nexxen",
    "VIDAA",
    "Telly",
]


@dataclass(frozen=True)
class Settings:
    linkedin_client_id: str
    linkedin_client_secret: str
    linkedin_redirect_uri: str
    linkedin_scopes: str
    linkedin_organization_urn: str
    linkedin_token_path: Path
    linkedin_api_version: str
    openai_api_key: str
    post_mode: str
    timezone: str
    daily_run_time: str
    post_max_chars: int
    database_path: Path
    drafts_dir: Path
    images_dir: Path
    briefs_dir: Path
    log_dir: Path
    review_host: str
    review_port: int
    mock_openai: bool
    news_lookback_days: int
    request_timeout_seconds: float


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        linkedin_client_id=os.getenv("LINKEDIN_CLIENT_ID", ""),
        linkedin_client_secret=os.getenv("LINKEDIN_CLIENT_SECRET", ""),
        linkedin_redirect_uri=os.getenv(
            "LINKEDIN_REDIRECT_URI", "http://localhost:8080/linkedin/callback"
        ),
        linkedin_scopes=os.getenv("LINKEDIN_SCOPES", "openid profile w_member_social"),
        linkedin_organization_urn=os.getenv("LINKEDIN_ORGANIZATION_URN", ""),
        linkedin_token_path=Path(os.getenv("LINKEDIN_TOKEN_PATH", "data/linkedin_token.json")),
        linkedin_api_version=os.getenv("LINKEDIN_API_VERSION", "202606"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        post_mode=os.getenv("POST_MODE", "draft").lower(),
        timezone=os.getenv("TIMEZONE", "America/New_York"),
        daily_run_time=os.getenv("DAILY_RUN_TIME", "08:30"),
        post_max_chars=int(os.getenv("POST_MAX_CHARS", "3000")),
        database_path=Path(os.getenv("DATABASE_PATH", "data/ctv_agent.db")),
        drafts_dir=Path(os.getenv("DRAFTS_DIR", "data/drafts")),
        images_dir=Path(os.getenv("IMAGES_DIR", "data/images")),
        briefs_dir=Path(os.getenv("BRIEFS_DIR", "data/briefs")),
        log_dir=Path(os.getenv("LOG_DIR", "data/logs")),
        review_host=os.getenv("REVIEW_HOST", "127.0.0.1"),
        review_port=int(os.getenv("REVIEW_PORT", "8080")),
        mock_openai=os.getenv("MOCK_OPENAI", "false").lower() == "true",
        news_lookback_days=int(os.getenv("NEWS_LOOKBACK_DAYS", "7")),
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "20")),
    )
