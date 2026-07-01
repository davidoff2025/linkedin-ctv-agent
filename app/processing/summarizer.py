from __future__ import annotations

from app.storage.models import ScoredTopic


def build_topic_brief(topic: ScoredTopic) -> str:
    article = topic.article
    return "\n".join(
        [
            f"Title: {article.title}",
            f"Source: {article.source}",
            f"Published: {article.published_at}",
            f"URL: {article.url}",
            f"Keyword: {article.keyword}",
            f"Summary: {article.summary}",
            f"Score: {topic.total:.2f} ({topic.rationale})",
        ]
    )
