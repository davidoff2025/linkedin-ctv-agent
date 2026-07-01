from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from app.processing.topic_selector import ThemeBrief
from app.storage.models import QualityDecision, ScoredTopic


def save_daily_brief(
    briefs_dir: Path,
    scored_topics: list[ScoredTopic],
    decisions: list[QualityDecision],
    theme_brief: ThemeBrief,
    today: str | None = None,
) -> tuple[Path, Path]:
    briefs_dir.mkdir(parents=True, exist_ok=True)
    date_slug = today or datetime.now().date().isoformat()
    markdown_path = briefs_dir / f"{date_slug}-brief.md"
    json_path = briefs_dir / f"{date_slug}-brief.json"
    markdown_path.write_text(
        _render_markdown(scored_topics, decisions, theme_brief),
        encoding="utf-8",
    )
    json_path.write_text(json.dumps(_brief_payload(theme_brief), indent=2) + "\n", encoding="utf-8")
    return markdown_path, json_path


def load_latest_brief(briefs_dir: Path) -> dict:
    files = sorted(briefs_dir.glob("*-brief.json"), key=lambda path: path.stat().st_mtime)
    if not files:
        raise FileNotFoundError("No brief JSON found. Run: python main.py brief")
    return json.loads(files[-1].read_text(encoding="utf-8"))


def _render_markdown(
    scored_topics: list[ScoredTopic],
    decisions: list[QualityDecision],
    theme_brief: ThemeBrief,
) -> str:
    decision_by_url = {decision.article.url: decision for decision in decisions}
    lines = [
        "# Daily CTV Intelligence Brief",
        "",
        f"## Selected Theme: {theme_brief.selected_theme}",
        "",
        f"Suggested LinkedIn thesis: {theme_brief.linkedin_angle}",
        "",
        f"Why this matters: {theme_brief.why_this_matters}",
        "",
        "## Source Links",
        "",
    ]
    lines.extend(f"- {url}" for url in theme_brief.source_urls)
    lines.extend(["", "## Top 10 Candidate Stories", ""])
    for index, topic in enumerate(scored_topics[:10], start=1):
        decision = decision_by_url.get(topic.article.url)
        status = decision.status if decision else "KEEP"
        reason = decision.reason if decision else topic.rationale
        lines.extend(
            [
                f"{index}. {topic.article.title}",
                f"   - Source: {topic.article.source}",
                f"   - Score: {topic.total:.2f}",
                f"   - Quality: {status} - {reason}",
                f"   - URL: {topic.article.url}",
            ]
        )
    lines.extend(["", "## Facts Safe To Cite", ""])
    lines.extend(f"- {fact}" for fact in theme_brief.key_facts)
    lines.extend(["", "## Claims To Avoid", ""])
    lines.extend(f"- {claim}" for claim in theme_brief.claims_to_avoid)
    return "\n".join(lines) + "\n"


def _brief_payload(theme_brief: ThemeBrief) -> dict:
    return {
        "selected_theme": theme_brief.selected_theme,
        "key_facts": theme_brief.key_facts,
        "source_urls": theme_brief.source_urls,
        "why_this_matters": theme_brief.why_this_matters,
        "linkedin_angle": theme_brief.linkedin_angle,
        "claims_to_avoid": theme_brief.claims_to_avoid,
        "supporting_topics": [
            {
                "score": topic.total,
                "rationale": topic.rationale,
                "article": asdict(topic.article),
            }
            for topic in theme_brief.supporting_topics
        ],
    }
