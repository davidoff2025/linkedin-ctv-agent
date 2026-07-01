from __future__ import annotations

from app.collectors.google_news import collect_google_news
from app.collectors.rss_collector import collect_rss_feeds
from app.collectors.source_registry import Source
from app.storage.models import Article


def collect_company_newsrooms(
    sources: list[Source],
    topics: dict[str, list[str]],
    timeout: float,
    lookback_days: int = 7,
) -> list[Article]:
    articles: list[Article] = []
    company_sources = [source for source in sources if source.category in {"COMPANY_NEWSROOM", "RETAIL_MEDIA"}]
    articles.extend(collect_rss_feeds(company_sources, topics, timeout, lookback_days))
    no_rss_sources = [source for source in company_sources if not source.rss_url]
    if no_rss_sources:
        keywords = [keyword for values in topics.values() for keyword in values]
        articles.extend(
            collect_google_news(
                keywords[:20],
                timeout,
                lookback_days,
                no_rss_sources,
                topics,
            )
        )
    return articles
