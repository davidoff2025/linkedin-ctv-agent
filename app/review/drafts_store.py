from __future__ import annotations

from pathlib import Path

from app.storage.models import Draft, ScoredTopic


def save_draft_files(drafts_dir: Path, draft: Draft, topic: ScoredTopic) -> Path:
    drafts_dir.mkdir(parents=True, exist_ok=True)
    path = drafts_dir / f"draft-{draft.id}.md"
    path.write_text(
        "\n".join(
            [
                f"# LinkedIn Draft {draft.id}",
                "",
                f"Status: {draft.status}",
                f"Mode: {draft.mode}",
                f"Topic: {draft.topic_title}",
                f"Source: {draft.topic_url}",
                f"Image: {draft.image_path}",
                f"Score: {topic.total:.2f}",
                "",
                "## Post",
                "",
                draft.post_text,
                "",
            ]
        ),
        encoding="utf-8",
    )
    return path
