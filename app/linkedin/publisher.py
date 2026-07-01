from __future__ import annotations

import httpx

from app.linkedin.errors import (
    LinkedInMissingPermissionError,
    LinkedInPostCreationError,
    LinkedInTokenExpiredError,
)

POSTS_URL = "https://api.linkedin.com/rest/posts"


def publish_image_post(
    access_token: str,
    author_urn: str,
    text: str,
    image_asset: str,
    timeout: float,
    api_version: str,
) -> str:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Linkedin-Version": api_version,
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json",
    }
    payload = {
        "author": author_urn,
        "commentary": text,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "content": {
            "media": {
                "altText": "CTV monetization infographic",
                "id": image_asset,
            }
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    with httpx.Client(timeout=timeout) as client:
        response = client.post(POSTS_URL, headers=headers, json=payload)
        _raise_post_error(response)
    return response.headers.get("x-restli-id") or response.headers.get("X-RestLi-Id", "")


def _raise_post_error(response: httpx.Response) -> None:
    if response.status_code < 400:
        return
    if response.status_code == 401:
        raise LinkedInTokenExpiredError(
            "LinkedIn token was rejected while creating the post. Run: python main.py linkedin-auth"
        )
    if response.status_code == 403:
        raise LinkedInMissingPermissionError(
            "LinkedIn denied post creation. Check w_member_social for personal "
            "posts, or organization permissions for company page posts."
        )
    raise LinkedInPostCreationError(
        f"LinkedIn failed to create the post: HTTP {response.status_code} {response.text[:300]}"
    )
