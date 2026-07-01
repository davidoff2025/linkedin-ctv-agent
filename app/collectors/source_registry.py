from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

import yaml


CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


@dataclass(frozen=True)
class Source:
    name: str
    category: str
    homepage_url: str
    rss_url: str | None
    source_quality_score: int
    topic_tags: list[str]
    priority: int
    notes: str = ""


def load_sources(path: Path | None = None) -> list[Source]:
    source_path = path or CONFIG_DIR / "sources.yaml"
    payload = yaml.safe_load(source_path.read_text(encoding="utf-8"))
    return [Source(**item) for item in payload["sources"]]


def load_topics(path: Path | None = None) -> dict[str, list[str]]:
    topic_path = path or CONFIG_DIR / "topics.yaml"
    payload = yaml.safe_load(topic_path.read_text(encoding="utf-8"))
    return payload["topic_groups"]


def source_quality_map(sources: list[Source]) -> dict[str, int]:
    return {source.name: source.source_quality_score for source in sources}


def source_by_name(sources: list[Source]) -> dict[str, Source]:
    return {source.name: source for source in sources}


def all_topic_keywords(topics: dict[str, list[str]]) -> list[str]:
    seen: set[str] = set()
    keywords: list[str] = []
    for values in topics.values():
        for value in values:
            lowered = value.lower()
            if lowered not in seen:
                keywords.append(value)
                seen.add(lowered)
    return keywords


def tags_for_text(text: str, topics: dict[str, list[str]]) -> list[str]:
    haystack = text.lower()
    tags = [
        group
        for group, keywords in topics.items()
        if any(keyword_matches(haystack, keyword) for keyword in keywords)
    ]
    return tags


def keyword_matches(haystack: str, keyword: str) -> bool:
    lowered = keyword.lower()
    if lowered == "fast" and "fast company" in haystack:
        haystack = haystack.replace("fast company", "")
    if len(lowered) <= 4:
        return re.search(rf"\b{re.escape(lowered)}\b", haystack) is not None
    return lowered in haystack
