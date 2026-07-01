from __future__ import annotations

import httpx

from app.storage.models import ScoredTopic
from app.utils.text_utils import truncate

SYSTEM_PROMPT = """You are a senior CTV/OTT/AdTech strategist writing LinkedIn thought
leadership for executives. Your job is not to summarize news. Your job is to turn a
news signal into a sharp commercial argument about CTV monetization, Smart TV OS
power, FAST/AVOD economics, retail media, measurement, data, and programmatic demand.
Write with authority, specificity, and a clear point of view."""


def write_post(
    topic: ScoredTopic,
    brief: str,
    api_key: str,
    max_chars: int,
    mock: bool = False,
) -> str:
    if mock or not api_key:
        return _mock_post(topic, max_chars)

    prompt = f"""
Create one professional LinkedIn post in English.
Audience: CTV / OTT / AdTech executives.
Requirements:
- Target 2,200-2,800 characters, but never exceed {max_chars} characters.
- First line must be a strong attention-grabbing headline with tension or contrarian POV.
- Do not start with "The news..." or "Today...".
- No generic summary and no generic market-growth language.
- Make a specific strategic argument that could only fit CTV/OTT/AdTech.
- Use short paragraphs optimized for LinkedIn reading.
- Include one compact checklist or numbered list.
- Include 4-7 relevant hashtags.
- Explain why this matters commercially: inventory quality, ad yield, measurement,
  audience access, platform control, or premium CPM logic.
- Name the underlying business tension clearly.
- Use concrete industry concepts: SSAI, EPG, Smart TV OS, ACR, FAST, AVOD,
  retail media, programmatic CTV, fill rate, CPM, attribution, brand safety.
- Do not invent facts beyond this brief.
- If the source is thin, use it only as a market signal and say so implicitly.

Suggested structure:
1. Strong headline.
2. Short setup: what people will misunderstand.
3. Core argument: what is really changing.
4. Checklist/formula executives should watch.
5. Closing takeaway.

Brief:
{brief}
"""
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4.1-mini",
        "input": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
    }
    with httpx.Client(timeout=60) as client:
        response = client.post(
            "https://api.openai.com/v1/responses",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
    text = _extract_response_text(response.json())
    return _ensure_hashtags(truncate(text, max_chars), max_chars)


def _extract_response_text(payload: dict) -> str:
    if payload.get("output_text"):
        return str(payload["output_text"]).strip()
    parts: list[str] = []
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"}:
                parts.append(content.get("text", ""))
    return "\n".join(parts).strip()


def _mock_post(topic: ScoredTopic, max_chars: int) -> str:
    title = topic.article.title
    headline = _headline_for(topic)
    text = "\n\n".join(
        [
            headline,
            (
                "CTV advertising is growing.\n"
                "Ad-supported streaming is growing.\n"
                "FAST channels are everywhere."
            ),
            "So why are so many FAST channels still struggling to become profitable?",
            (
                "Because the real problem is not a lack of ad demand. The problem is "
                "that too many channels have not yet proven their advertising value."
            ),
            (
                f'The news hook: "{title}." But the larger market signal is more '
                "important than the headline itself: distribution is becoming easier "
                "than monetization."
            ),
            (
                "A channel can launch with content, EPG placement, playout, SSAI, "
                "and programmatic demand. But advertisers are not buying one more "
                "tile in the guide. They are buying a business case."
            ),
            "They are looking for:",
            (
                "1. Defined audiences\n"
                "2. Verified viewing\n"
                "3. Measurable outcomes\n"
                "4. Brand-safe environments\n"
                "5. Contextual signals\n"
                "6. Premium attention"
            ),
            (
                "Without those, CTV and FAST inventory becomes commoditized. The "
                "market moves from premium attention to cheap reach very quickly."
            ),
            (
                "The next phase will not be won by simply launching more channels. "
                "It will be won by companies that can turn viewing environments into "
                "trusted advertising products."
            ),
            "The operating question is changing:",
            '"How do we get distribution?" is being replaced by:',
            (
                '"Why should an advertiser pay a premium for this audience, '
                'in this context, on this screen?"'
            ),
            (
                "That is where Smart TV OS, ACR data, retail media, programmatic CTV, "
                "and better packaging all converge."
            ),
            "#CTV #OTT #AdTech #FAST #AVOD #RetailMedia #ProgrammaticCTV",
        ]
    )
    return _ensure_hashtags(text, max_chars)


def write_post_from_brief(
    brief: dict,
    api_key: str,
    max_chars: int,
    mock: bool = False,
) -> str:
    if mock or not api_key:
        return _mock_post_from_brief(brief, max_chars)

    prompt = f"""
Create one professional LinkedIn post in English from this daily intelligence brief.
Audience: senior CTV / OTT / AdTech / Smart TV OS professionals.

Hard requirements:
- Under {max_chars} characters.
- Strong first sentence with a clear strategic thesis.
- Do not summarize the sources one by one.
- Connect the theme to a larger industry trend.
- Explain why it matters commercially.
- Include 3 to 6 hashtags.
- Avoid fake statistics and unsupported claims.
- Avoid generic phrases like "game changer", "revolutionary", and "unlock the future".

Daily intelligence brief:
{brief}
"""
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4.1-mini",
        "input": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.65,
    }
    with httpx.Client(timeout=60) as client:
        response = client.post(
            "https://api.openai.com/v1/responses",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
    return _ensure_hashtags(_extract_response_text(response.json()), max_chars)


def _headline_for(topic: ScoredTopic) -> str:
    title = topic.article.title.lower()
    if "fast" in title:
        return "FAST is not broken. Weak monetization architecture is."
    if "programmatic" in title:
        return "Programmatic CTV is growing up. The easy money phase is over."
    if "retail media" in title:
        return "Retail media is pulling CTV closer to the cash register."
    if "smart tv" in title or "os" in title:
        return "The Smart TV OS is becoming the new CTV monetization layer."
    return "CTV monetization is shifting from more inventory to better proof."


def _mock_post_from_brief(brief: dict, max_chars: int) -> str:
    text = "\n\n".join(
        [
            brief.get("linkedin_angle", "CTV monetization is shifting from inventory to proof."),
            brief.get("why_this_matters", ""),
            "The industry signal is not just the headline. It is the operating question underneath it.",
            (
                "For CTV leaders, the next advantage will come from better audience access, "
                "cleaner data signals, stronger packaging, clearer measurement, and a more "
                "defensible reason for buyers to pay premium CPMs."
            ),
            (
                "That matters because FAST and AVOD distribution can scale faster than "
                "the commercial infrastructure around it. More channels create more ad "
                "opportunities, but they do not automatically create better yield."
            ),
            "What executives should watch:",
            "\n".join(f"{i + 1}. {fact}" for i, fact in enumerate(brief.get("key_facts", [])[:4])),
            (
                "The takeaway: more distribution can create reach, but better monetization "
                "requires proof of value."
            ),
            (
                "The companies that win will be the ones that connect content, context, "
                "data, demand, and outcomes into a product advertisers can understand and trust."
            ),
            "#CTV #OTT #AdTech #FAST #AVOD #ProgrammaticCTV",
        ]
    )
    return _ensure_hashtags(text, max_chars)


def _ensure_hashtags(text: str, max_chars: int) -> str:
    hashtags = "#CTV #OTT #AdTech #FAST #AVOD #RetailMedia"
    if "#" in text and len(text) <= max_chars:
        return text
    body_limit = max(0, max_chars - len(hashtags) - 2)
    body = truncate(text.split("#")[0].strip(), body_limit)
    return f"{body}\n\n{hashtags}"[:max_chars]
