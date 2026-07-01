from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree

import httpx

from app.collectors.source_registry import Source, tags_for_text
from app.storage.models import Article
from app.utils.text_utils import clean_text


def collect_rss_feeds(
    sources: list[Source],
    topics: dict[str, list[str]],
    timeout: float,
    lookback_days: int = 7,
) -> list[Article]:
    articles: list[Article] = []
    lowered_keywords = [keyword.lower() for values in topics.values() for keyword in values]
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        for source in sources:
            if not source.rss_url:
                continue
            try:
                response = client.get(source.rss_url)
                response.raise_for_status()
            except (httpx.HTTPError, ValueError):
                continue
            try:
                articles.extend(
                    _parse_feed(response.text, source, lowered_keywords, topics, lookback_days)
                )
            except ElementTree.ParseError:
                continue
    return articles


def _parse_feed(
    xml_text: str,
    source: Source | str,
    lowered_keywords: list[str],
    topics: dict[str, list[str]] | None = None,
    lookback_days: int = 7,
) -> list[Article]:
    source_obj = _coerce_source(source)
    root = ElementTree.fromstring(xml_text)
    items = root.findall("./channel/item") or root.findall("{http://www.w3.org/2005/Atom}entry")
    articles: list[Article] = []
    for item in items:
        title = clean_text(_find_text(item, "title"))
        summary = clean_text(_find_text(item, "description") or _find_text(item, "summary"))
        haystack = f"{title} {summary}".lower()
        matched = next((keyword for keyword in lowered_keywords if keyword in haystack), "")
        if not matched:
            continue
        url = clean_text(_find_text(item, "link"))
        if not url:
            link_node = item.find("{http://www.w3.org/2005/Atom}link")
            url = link_node.attrib.get("href", "") if link_node is not None else ""
        published_at = _parse_date(_find_text(item, "pubDate") or _find_text(item, "updated"))
        if _is_older_than(published_at, lookback_days):
            continue
        if not title or not url:
            continue
        topic_tags = tuple(tags_for_text(haystack, topics or {})) or tuple(source_obj.topic_tags)
        articles.append(
            Article(
                title=title,
                url=url,
                source=source_obj.name,
                published_at=published_at,
                summary=summary,
                keyword=matched,
                snippet=summary,
                topic_tags=topic_tags,
                source_quality_score=source_obj.source_quality_score,
                collection_method="rss",
            )
        )
    return articles


def _parse_date(value: str | None) -> str:
    if not value:
        return datetime.now(UTC).isoformat()
    try:
        return parsedate_to_datetime(value).astimezone(UTC).isoformat()
    except (TypeError, ValueError):
        return datetime.now(UTC).isoformat()


def _is_older_than(published_at: str, lookback_days: int) -> bool:
    try:
        published = datetime.fromisoformat(published_at)
    except ValueError:
        return False
    return published < datetime.now(UTC) - timedelta(days=lookback_days)


def _find_text(item: ElementTree.Element, name: str) -> str | None:
    value = item.findtext(name)
    if value:
        return value
    for child in item:
        if child.tag.endswith(name):
            return child.text
    return None


def _coerce_source(source: Source | str) -> Source:
    if isinstance(source, Source):
        return source
    return Source(
        name=source,
        category="LEGACY",
        homepage_url="",
        rss_url=None,
        source_quality_score=5,
        topic_tags=[],
        priority=5,
    )
