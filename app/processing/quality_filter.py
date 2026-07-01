from __future__ import annotations

from app.storage.models import Article, QualityDecision


REJECT_PATTERNS = {
    "market size",
    "statistics",
    "forecast",
    "cagr",
    "market share",
    "industry report",
    "research report",
    "top companies",
    "what is",
    "guide to",
    "best devices",
    "review:",
    "coupon",
    "promo code",
}

THIN_SOURCES = {"openpr", "ein presswire", "globenewswire", "pr newswire"}

KEEP_SIGNALS = {
    "partnership",
    "launch",
    "deal",
    "distribution",
    "measurement",
    "identity",
    "retail media",
    "programmatic",
    "acr",
    "ad platform",
    "advertising",
    "monetization",
    "earnings",
    "results",
}


def classify_article(article: Article) -> QualityDecision:
    text = f"{article.title} {article.summary} {article.snippet}".lower()
    source = article.source.lower()
    if any(pattern in text for pattern in REJECT_PATTERNS):
        return QualityDecision(article, "REJECT", "Generic SEO/report/listicle pattern.")
    if any(thin_source in source for thin_source in THIN_SOURCES):
        return QualityDecision(article, "REJECT", "Low-quality syndicated press source.")
    if len(article.summary or article.snippet or article.title) < 80:
        return QualityDecision(article, "MAYBE", "Thin snippet; needs support from better sources.")
    if article.source_quality_score >= 8 and any(signal in text for signal in KEEP_SIGNALS):
        return QualityDecision(article, "KEEP", "High-quality source with strategic news signal.")
    if any(signal in text for signal in KEEP_SIGNALS):
        return QualityDecision(article, "KEEP", "Contains strategic CTV/AdTech signal.")
    return QualityDecision(article, "MAYBE", "Relevant but strategic importance is unclear.")


def filter_articles(articles: list[Article]) -> list[QualityDecision]:
    return [classify_article(article) for article in articles]
