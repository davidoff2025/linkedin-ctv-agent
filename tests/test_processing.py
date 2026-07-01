from __future__ import annotations

from app.processing.dedupe import dedupe_articles
from app.processing.scoring import score_articles
from app.processing.topic_selector import select_topic
from app.storage.models import Article


def test_dedupe_removes_similar_titles():
    articles = [
        Article(
            "Roku expands CTV ads",
            "https://a.test/1",
            "AdExchanger",
            "2026-07-01T00:00:00+00:00",
            "",
            "Roku",
        ),
        Article(
            "Roku expands CTV advertising",
            "https://a.test/2",
            "AdExchanger",
            "2026-07-01T00:00:00+00:00",
            "",
            "Roku",
        ),
    ]

    assert len(dedupe_articles(articles, threshold=0.75)) == 1


def test_scoring_and_selection_prefers_strategic_topic():
    articles = [
        Article(
            "Retail media and programmatic CTV converge",
            "https://a.test/1",
            "AdExchanger",
            "2026-07-01T00:00:00+00:00",
            "ACR data and monetization",
            "retail media networks",
        ),
        Article(
            "Minor streaming app update",
            "https://a.test/2",
            "Unknown",
            "2026-07-01T00:00:00+00:00",
            "",
            "CTV",
        ),
    ]

    selected = select_topic(score_articles(articles, previous_titles=[]))

    assert selected.article.url == "https://a.test/1"
