from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from app.linkedin.errors import LinkedInTokenExpiredError

EXPIRY_SAFETY_SECONDS = 120


@dataclass(frozen=True)
class LinkedInToken:
    access_token: str
    expires_at: int
    person_urn: str
    scope: str = ""


def save_token(path: Path, token: LinkedInToken) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "access_token": token.access_token,
                "expires_at": token.expires_at,
                "person_urn": token.person_urn,
                "scope": token.scope,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    os.chmod(path, 0o600)


def load_token(path: Path) -> LinkedInToken:
    if not path.exists():
        raise FileNotFoundError(
            f"No LinkedIn token found at {path}. Run: python main.py linkedin-auth"
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    token = LinkedInToken(
        access_token=data["access_token"],
        expires_at=int(data.get("expires_at") or 0),
        person_urn=data["person_urn"],
        scope=data.get("scope", ""),
    )
    if token.expires_at and time.time() >= token.expires_at - EXPIRY_SAFETY_SECONDS:
        raise LinkedInTokenExpiredError(
            "LinkedIn access token is expired or close to expiring. "
            "Run: python main.py linkedin-auth"
        )
    return token
