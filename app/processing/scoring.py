from __future__ import annotations

from datetime import UTC, datetime

from app.collectors.source_registry import keyword_matches
from app.storage.models import Article, ScoredTopic

STRATEGIC_TERMS = {
    "retail media": 0.2,
    "programmatic": 0.18,
    "operating system": 0.18,
    "smart tv os": 0.2,
    "fast": 0.16,
    "avod": 0.14,
    "acr": 0.16,
    "monetization": 0.2,
    "ads": 0.1,
    "advertising": 0.14,
    "partnership": 0.12,
    "distribution": 0.12,
    "measurement": 0.16,
    "identity": 0.14,
    "outcomes": 0.14,
    "earnings": 0.12,
    "platform": 0.12,
}

EXECUTIVE_TERMS = {
    "strategy",
    "monetization",
    "advertising",
    "measurement",
    "platform",
    "retail media",
    "programmatic",
    "data",
    "partnership",
    "distribution",
    "revenue",
}


def score_articles(
    articles: list[Article],
    previous_titles: list[str],
    topic_keywords: list[str] | None = None,
) -> list[ScoredTopic]:
    return sorted(
        [_score_article(article, previous_titles, topic_keywords or []) for article in articles],
        key=lambda topic: topic.total,
        reverse=True,
    )


def _score_article(
    article: Article,
    previous_titles: list[str],
    topic_keywords: list[str],
) -> ScoredTopic:
    haystack = f"{article.title} {article.summary} {article.keyword}".lower()
    relevance = min(
        1.0,
        sum(1 for keyword in topic_keywords if keyword_matches(haystack, keyword)) / 5,
    )
    source_quality = article.source_quality_score / 10
    recency = _recency_score(article.published_at)
    strategic = min(
        1.0,
        0.45 + sum(weight for term, weight in STRATEGIC_TERMS.items() if term in haystack),
    )
    novelty = _novelty_score(article.title, previous_titles)
    executive_interest = min(1.0, sum(0.12 for term in EXECUTIVE_TERMS if term in haystack))
    total = (
        source_quality * 0.20
        + relevance * 0.25
        + strategic * 0.25
        + recency * 0.10
        + novelty * 0.10
        + executive_interest * 0.10
    )
    rationale = (
        f"relevance={relevance:.2f}, source={source_quality:.2f}, recency={recency:.2f}, "
        f"strategic={strategic:.2f}, novelty={novelty:.2f}, "
        f"executive_interest={executive_interest:.2f}"
    )
    return ScoredTopic(
        article,
        relevance,
        source_quality,
        recency,
        strategic,
        novelty,
        executive_interest,
        total,
        rationale,
    )


def _recency_score(published_at: str) -> float:
    try:
        published = datetime.fromisoformat(published_at)
    except ValueError:
        return 0.5
    age_days = max(0.0, (datetime.now(UTC) - published).total_seconds() / 86_400)
    return max(0.1, 1.0 - (age_days / 7))


def _novelty_score(title: str, previous_titles: list[str]) -> float:
    lowered = title.lower()
    if not previous_titles:
        return 1.0
    overlap = max(
        (len(set(lowered.split()) & set(old.lower().split())) / 10 for old in previous_titles),
        default=0,
    )
    return max(0.1, 1.0 - overlap)
