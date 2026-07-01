from __future__ import annotations

from app.storage.models import ScoredTopic


def build_image_prompt(topic: ScoredTopic) -> str:
    return (
        "Create a polished cartoon-style LinkedIn infographic, landscape format, executive "
        "AdTech presentation quality. Theme: the gap between CTV distribution and real "
        "monetization. Left side: many small FAST/AVOD channel tiles falling into a "
        "commodity trap labeled low fill, low CPM, weak data, poor measurement. Center: "
        "a bridge over a gap labeled proof of advertising value. Right side: a premium "
        "smart TV/CTV monetization platform with audience signals, ACR data, retail media "
        "outcomes, brand safety, and programmatic pipes. Include concise readable labels, "
        "clear visual hierarchy, bright professional colors, no real company logos, no "
        f"brand marks. News inspiration: {topic.article.title}"
    )


def build_image_prompt_from_brief(brief: dict) -> str:
    return (
        "Professional editorial cartoon for a LinkedIn post. Minimal readable text, "
        "no real company logos. Visual metaphor for this CTV/AdTech strategic thesis: "
        f"{brief.get('linkedin_angle', '')}. Show the strategic tension: "
        f"{brief.get('why_this_matters', '')}. Use one clear metaphor such as a Smart TV "
        "homescreen as a marketplace, a TV OS control tower connecting content, ads, "
        "data and commerce, or FAST channels as storefronts inside a TV platform. "
        "Make it polished, executive, suitable for CTV / OTT / AdTech professionals."
    )
