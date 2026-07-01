from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from xml.etree import ElementTree

import httpx

from app.collectors.source_registry import Source, tags_for_text
from app.storage.models import Article
from app.utils.text_utils import clean_text

GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"


def collect_google_news(
    keywords: list[str],
    timeout: float,
    lookback_days: int = 7,
    sources: list[Source] | None = None,
    topics: dict[str, list[str]] | None = None,
) -> list[Article]:
    articles: list[Article] = []
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        queries = _build_queries(keywords, sources or [], lookback_days)
        source_lookup = {source.name.lower(): source for source in sources or []}
        for keyword, query_text in queries:
            query = quote_plus(query_text)
            response = client.get(GOOGLE_NEWS_RSS.format(query=query))
            response.raise_for_status()
            root = ElementTree.fromstring(response.text)
            for item in root.findall("./channel/item"):
                title = clean_text(item.findtext("title"))
                url = clean_text(item.findtext("link"))
                published = _parse_date(item.findtext("pubDate"))
                if _is_older_than(published, lookback_days):
                    continue
                source = clean_text(item.findtext("source")) or "Google News"
                summary = clean_text(item.findtext("description"))
                if title and url:
                    source_obj = source_lookup.get(source.lower())
                    tags = tags_for_text(f"{title} {summary}", topics or {})
                    articles.append(
                        Article(
                            title=title,
                            url=url,
                            source=source,
                            published_at=published,
                            summary=summary,
                            keyword=keyword,
                            snippet=summary,
                            topic_tags=tuple(tags),
                            source_quality_score=(
                                source_obj.source_quality_score if source_obj else 4
                            ),
                            collection_method="google_news",
                        )
                    )
    return articles


def _parse_date(value: str | None) -> str:
    if not value:
        return datetime.now(UTC).isoformat()
    return parsedate_to_datetime(value).astimezone(UTC).isoformat()


def _is_older_than(published_at: str, lookback_days: int) -> bool:
    try:
        published = datetime.fromisoformat(published_at)
    except ValueError:
        return False
    return published < datetime.now(UTC) - timedelta(days=lookback_days)


def _build_queries(
    keywords: list[str],
    sources: list[Source],
    lookback_days: int,
) -> list[tuple[str, str]]:
    queries = [(keyword, f'"{keyword}" when:{lookback_days}d') for keyword in keywords]
    for source in sources:
        if source.rss_url:
            continue
        for tag in source.topic_tags[:2]:
            queries.append((source.name, f'"{source.name}" "{tag}" when:{lookback_days}d'))
    return queries
