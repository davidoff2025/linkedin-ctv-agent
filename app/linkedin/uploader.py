from __future__ import annotations

from pathlib import Path

import httpx

from app.linkedin.errors import (
    LinkedInImageUploadError,
    LinkedInMissingPermissionError,
    LinkedInTokenExpiredError,
)

INITIALIZE_UPLOAD_URL = "https://api.linkedin.com/rest/images?action=initializeUpload"


def upload_image(
    access_token: str,
    owner_urn: str,
    image_path: Path,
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
        "initializeUploadRequest": {
            "owner": owner_urn,
        }
    }
    with httpx.Client(timeout=timeout) as client:
        response = client.post(INITIALIZE_UPLOAD_URL, headers=headers, json=payload)
        _raise_upload_error(response, "initialize image upload")
        value = response.json()["value"]
        upload_url = value["uploadUrl"]
        image_urn = value["image"]

        upload_headers = {"Content-Type": "application/octet-stream"}
        upload_response = client.put(
            upload_url,
            headers=upload_headers,
            content=image_path.read_bytes(),
        )
        _raise_upload_error(upload_response, "upload image binary")
    return image_urn


def _raise_upload_error(response: httpx.Response, step: str) -> None:
    if response.status_code < 400:
        return
    if response.status_code == 401:
        raise LinkedInTokenExpiredError(
            "LinkedIn token was rejected while trying to upload the image. "
            "Run: python main.py linkedin-auth"
        )
    if response.status_code == 403:
        raise LinkedInMissingPermissionError(
            "LinkedIn denied image upload permission. Check w_member_social or "
            "organization permissions for the selected author."
        )
    raise LinkedInImageUploadError(
        f"LinkedIn failed to {step}: HTTP {response.status_code} {response.text[:300]}"
    )
