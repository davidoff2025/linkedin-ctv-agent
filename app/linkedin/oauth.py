from __future__ import annotations

import secrets
import time
from urllib.parse import urlencode

import httpx

from app.config import Settings

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"


def build_authorization_url(settings: Settings) -> tuple[str, str]:
    state = secrets.token_urlsafe(24)
    query = urlencode(
        {
            "response_type": "code",
            "client_id": settings.linkedin_client_id,
            "redirect_uri": settings.linkedin_redirect_uri,
            "scope": settings.linkedin_scopes,
            "state": state,
        }
    )
    return f"{AUTH_URL}?{query}", state


def exchange_code_for_token(settings: Settings, code: str) -> dict:
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.linkedin_redirect_uri,
        "client_id": settings.linkedin_client_id,
        "client_secret": settings.linkedin_client_secret,
    }
    with httpx.Client(timeout=settings.request_timeout_seconds) as client:
        response = client.post(TOKEN_URL, data=data)
        response.raise_for_status()
    token = response.json()
    token["expires_at"] = int(time.time()) + int(token.get("expires_in", 0))
    return token


def fetch_person_urn(access_token: str, timeout: float) -> str:
    headers = {"Authorization": f"Bearer {access_token}"}
    with httpx.Client(timeout=timeout) as client:
        response = client.get(USERINFO_URL, headers=headers)
        response.raise_for_status()
    sub = response.json()["sub"]
    return f"urn:li:person:{sub}"
