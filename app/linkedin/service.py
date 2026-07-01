from __future__ import annotations

from pathlib import Path

from app.config import Settings
from app.linkedin.errors import LinkedInCharacterLimitError
from app.linkedin.publisher import publish_image_post
from app.linkedin.token_store import load_token
from app.linkedin.uploader import upload_image
from app.storage.db import connect, get_draft, latest_draft, mark_draft_status
from app.storage.models import Draft


def resolve_author_urn(settings: Settings, token_person_urn: str) -> str:
    return settings.linkedin_organization_urn or token_person_urn


def resolve_draft(settings: Settings, draft_id: str) -> Draft:
    with connect(settings.database_path) as conn:
        if draft_id == "latest":
            draft = latest_draft(conn)
            if not draft:
                raise RuntimeError("No draft exists yet.")
            return draft
        return get_draft(conn, int(draft_id))


def publish_draft(settings: Settings, draft_id: str) -> str:
    draft = resolve_draft(settings, draft_id)
    if len(draft.post_text) > settings.post_max_chars:
        raise LinkedInCharacterLimitError(
            f"Draft is {len(draft.post_text)} characters; limit is {settings.post_max_chars}."
        )
    image_path = Path(draft.image_path)
    if not image_path.exists():
        raise FileNotFoundError(f"Draft image not found: {image_path}")

    token = load_token(settings.linkedin_token_path)
    author_urn = resolve_author_urn(settings, token.person_urn)
    asset_urn = upload_image(
        token.access_token,
        author_urn,
        image_path,
        settings.request_timeout_seconds,
        settings.linkedin_api_version,
    )
    post_id = publish_image_post(
        token.access_token,
        author_urn,
        draft.post_text,
        asset_urn,
        settings.request_timeout_seconds,
        settings.linkedin_api_version,
    )
    with connect(settings.database_path) as conn:
        mark_draft_status(conn, draft.id, f"published:{post_id or 'created'}")
    return post_id
