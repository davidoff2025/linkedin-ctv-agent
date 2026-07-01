from __future__ import annotations

from app.generation.post_writer import write_post
from app.storage.models import Article, ScoredTopic


def test_mock_post_respects_max_chars():
    article = Article(
        "Smart TV OS ad platforms gain momentum",
        "https://example.com",
        "AdExchanger",
        "2026-07-01T00:00:00+00:00",
        "Summary",
        "Smart TV OS",
    )
    topic = ScoredTopic(article, 1, 1, 1, 1, 1, 1, 1, "test")

    post = write_post(topic, "brief", api_key="", max_chars=500, mock=True)

    assert len(post) <= 500
    assert "#CTV" in post
