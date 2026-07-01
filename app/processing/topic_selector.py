from __future__ import annotations

from dataclasses import dataclass

from app.collectors.source_registry import keyword_matches
from app.storage.models import ScoredTopic


THEME_TERMS = {
    "Smart TV OS monetization": {"smart tv", "operating system", "homescreen", "oem", "acr"},
    "FAST/AVOD economics": {"fast", "avod", "streaming channels", "distribution"},
    "Programmatic CTV measurement": {"programmatic", "measurement", "identity", "attribution"},
    "Retail media and CTV convergence": {"retail media", "commerce media", "shoppable"},
    "Platform/company strategy": {"roku", "amazon", "google tv", "samsung", "vizio", "xumo"},
}


@dataclass(frozen=True)
class ThemeBrief:
    selected_theme: str
    supporting_topics: list[ScoredTopic]
    key_facts: list[str]
    source_urls: list[str]
    why_this_matters: str
    linkedin_angle: str
    claims_to_avoid: list[str]


def select_topic(scored_topics: list[ScoredTopic]) -> ScoredTopic:
    return build_theme_brief(scored_topics).supporting_topics[0]


def build_theme_brief(scored_topics: list[ScoredTopic]) -> ThemeBrief:
    if not scored_topics:
        raise RuntimeError("No eligible CTV topics were collected today.")
    themes = _group_themes(scored_topics)
    selected_theme, topics = max(themes.items(), key=lambda item: _theme_score(item[1]))
    topics = sorted(topics, key=lambda topic: topic.total, reverse=True)[:5]
    return ThemeBrief(
        selected_theme=selected_theme,
        supporting_topics=topics,
        key_facts=[_fact_for(topic) for topic in topics[:3]],
        source_urls=[topic.article.url for topic in topics[:5]],
        why_this_matters=_why_it_matters(selected_theme),
        linkedin_angle=_linkedin_angle(selected_theme),
        claims_to_avoid=[
            "Do not claim market leadership unless a source proves it.",
            "Do not invent revenue, CPM, fill-rate, or audience-size numbers.",
            "Do not treat distribution as proof of monetization.",
        ],
    )


def _group_themes(scored_topics: list[ScoredTopic]) -> dict[str, list[ScoredTopic]]:
    themes: dict[str, list[ScoredTopic]] = {}
    for topic in scored_topics:
        text = f"{topic.article.title} {topic.article.summary}".lower()
        theme = next(
            (
                name
                for name, terms in THEME_TERMS.items()
                if any(keyword_matches(text, term) for term in terms)
            ),
            "CTV monetization signal",
        )
        themes.setdefault(theme, []).append(topic)
    return themes


def _theme_score(topics: list[ScoredTopic]) -> float:
    source_count = len({topic.article.source for topic in topics})
    support_bonus = min(source_count, 3) * 0.08
    official_bonus = 0.12 if any(topic.article.source_quality_score >= 9 for topic in topics) else 0
    return sum(topic.total for topic in topics[:5]) / min(len(topics), 5) + support_bonus + official_bonus


def _fact_for(topic: ScoredTopic) -> str:
    article = topic.article
    return f"{article.source}: {article.title}"


def _why_it_matters(theme: str) -> str:
    mapping = {
        "Smart TV OS monetization": (
            "Smart TV operating systems increasingly control discovery, data, and ad "
            "monetization at the living-room interface."
        ),
        "FAST/AVOD economics": (
            "FAST and AVOD growth creates inventory, but durable economics depend on "
            "packaging, measurement, audience proof, and premium demand."
        ),
        "Programmatic CTV measurement": (
            "Programmatic CTV is moving from reach buying toward measurable, "
            "outcome-oriented TV advertising."
        ),
        "Retail media and CTV convergence": (
            "Retail media brings commerce signals into TV, changing how brands judge "
            "CTV value."
        ),
        "Platform/company strategy": (
            "Platform control is becoming a strategic advantage in CTV monetization."
        ),
    }
    return mapping.get(theme, "This theme points to a larger CTV monetization shift.")


def _linkedin_angle(theme: str) -> str:
    mapping = {
        "Smart TV OS monetization": (
            "The Smart TV OS is becoming the monetization layer, not just the device UI."
        ),
        "FAST/AVOD economics": (
            "FAST is not broken; weak monetization architecture is the real problem."
        ),
        "Programmatic CTV measurement": (
            "Programmatic CTV is growing up: proof of value matters more than raw reach."
        ),
        "Retail media and CTV convergence": (
            "Retail media is pulling CTV closer to the cash register."
        ),
        "Platform/company strategy": (
            "CTV competition is shifting from content ownership to platform control."
        ),
    }
    return mapping.get(theme, "CTV monetization is shifting from more inventory to better proof.")
