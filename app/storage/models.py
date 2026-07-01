from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Article:
    title: str
    url: str
    source: str
    published_at: str
    summary: str
    keyword: str
    snippet: str = ""
    topic_tags: tuple[str, ...] = ()
    source_quality_score: int = 5
    collection_method: str = "unknown"


@dataclass(frozen=True)
class ScoredTopic:
    article: Article
    relevance: float
    source_quality: float
    recency: float
    strategic_importance: float
    novelty: float
    executive_interest: float
    total: float
    rationale: str


@dataclass(frozen=True)
class QualityDecision:
    article: Article
    status: str
    reason: str


@dataclass(frozen=True)
class Draft:
    id: int
    created_at: str
    mode: str
    topic_title: str
    topic_url: str
    post_text: str
    image_path: str
    status: str
