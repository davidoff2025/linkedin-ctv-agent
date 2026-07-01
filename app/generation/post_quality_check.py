from __future__ import annotations

from dataclasses import dataclass


BUZZWORDS = {"game changer", "revolutionary", "unlock the future", "cutting-edge"}
INDUSTRY_TERMS = {"ctv", "ott", "fast", "avod", "adtech", "smart tv", "programmatic"}


@dataclass(frozen=True)
class PostQualityResult:
    passed: bool
    issues: list[str]


def check_post_quality(post: str, max_chars: int) -> PostQualityResult:
    issues: list[str] = []
    lowered = post.lower()
    first_line = post.strip().splitlines()[0] if post.strip() else ""
    if len(post) > max_chars:
        issues.append(f"Character count exceeds {max_chars}.")
    if len(first_line) < 25:
        issues.append("Opening hook is too weak or too short.")
    if "#" not in post:
        issues.append("Missing hashtags.")
    if not any(term in lowered for term in INDUSTRY_TERMS):
        issues.append("Missing CTV/OTT/AdTech industry specificity.")
    if any(term in lowered for term in BUZZWORDS):
        issues.append("Contains generic buzzwords.")
    if lowered.count("the article") > 1 or lowered.startswith("this article"):
        issues.append("Sounds like a single-article summary.")
    if not any(term in lowered for term in {"because", "means", "shift", "why", "takeaway"}):
        issues.append("No clear strategic thesis or implication.")
    return PostQualityResult(not issues, issues)
