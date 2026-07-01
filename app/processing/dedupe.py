from __future__ import annotations

from difflib import SequenceMatcher
from urllib.parse import urlparse

from app.storage.models import Article
from app.utils.text_utils import clean_text


def dedupe_articles(articles: list[Article], threshold: float = 0.86) -> list[Article]:
    unique: list[Article] = []
    clusters: list[list[Article]] = []

    for article in articles:
        normalized_url = _normalize_url(article.url)
        normalized_title = clean_text(article.title).lower()
        matched_cluster = None
        for cluster in clusters:
            representative = cluster[0]
            if normalized_url == _normalize_url(representative.url):
                matched_cluster = cluster
                break
            if _same_story(normalized_title, representative, threshold):
                matched_cluster = cluster
                break
        if matched_cluster is None:
            clusters.append([article])
        else:
            matched_cluster.append(article)

    for cluster in clusters:
        unique.append(max(cluster, key=_article_quality_key))
    return unique


def _normalize_url(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.netloc.lower()}{parsed.path.rstrip('/')}"


def _same_story(normalized_title: str, representative: Article, threshold: float) -> bool:
    other_title = clean_text(representative.title).lower()
    if SequenceMatcher(None, normalized_title, other_title).ratio() >= threshold:
        return True
    shared_companies = set(normalized_title.split()) & set(other_title.split())
    event_terms = {"launch", "deal", "partnership", "distribution", "ads", "advertising"}
    return bool(shared_companies) and bool(event_terms & set(normalized_title.split()) & set(other_title.split()))


def _article_quality_key(article: Article) -> tuple[int, int, str]:
    original_preference = 1 if article.collection_method in {"rss", "company_newsroom"} else 0
    depth = len(article.summary or article.snippet)
    return (article.source_quality_score, original_preference, str(depth))
