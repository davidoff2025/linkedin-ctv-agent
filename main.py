from __future__ import annotations

import argparse
import webbrowser

from app.collectors.company_newsroom import collect_company_newsrooms
from app.collectors.google_news import collect_google_news
from app.collectors.rss_collector import collect_rss_feeds
from app.collectors.source_registry import all_topic_keywords, load_sources, load_topics
from app.config import Settings, load_settings
from app.generation.image_generator import generate_image
from app.generation.image_prompt import build_image_prompt_from_brief
from app.generation.post_quality_check import check_post_quality
from app.generation.post_writer import write_post_from_brief
from app.linkedin.auth_server import run_linkedin_auth
from app.linkedin.errors import LinkedInError
from app.linkedin.service import publish_draft
from app.processing.dedupe import dedupe_articles
from app.processing.daily_brief import load_latest_brief, save_daily_brief
from app.processing.quality_filter import filter_articles
from app.processing.scoring import score_articles
from app.processing.topic_selector import build_theme_brief
from app.review.local_review_server import run_review_server
from app.scheduler import start_scheduler
from app.storage.db import (
    connect,
    latest_draft,
    load_recent_articles,
    recent_titles,
    save_articles,
    save_draft,
)
from app.storage.models import Article, ScoredTopic
from app.utils.logger import setup_logger


def collect_command(settings: Settings) -> int:
    logger = setup_logger(settings.log_dir)
    sources = load_sources()
    topics = load_topics()
    keywords = all_topic_keywords(topics)
    logger.info("Loaded %s sources and %s topic keywords", len(sources), len(keywords))

    articles: list[Article] = []
    articles.extend(
        collect_rss_feeds(
            sources,
            topics,
            settings.request_timeout_seconds,
            settings.news_lookback_days,
        )
    )
    articles.extend(
        collect_company_newsrooms(
            sources,
            topics,
            settings.request_timeout_seconds,
            settings.news_lookback_days,
        )
    )
    articles.extend(
        collect_google_news(
            keywords[:30],
            settings.request_timeout_seconds,
            settings.news_lookback_days,
            sources,
            topics,
        )
    )
    unique_articles = dedupe_articles(articles)
    with connect(settings.database_path) as conn:
        saved_count = save_articles(conn, unique_articles)
    logger.info(
        "Collected %s articles, %s after dedupe, %s newly saved",
        len(articles),
        len(unique_articles),
        saved_count,
    )
    return 0


def brief_command(settings: Settings) -> int:
    logger = setup_logger(settings.log_dir)
    topics = load_topics()
    keywords = all_topic_keywords(topics)
    with connect(settings.database_path) as conn:
        articles = load_recent_articles(conn)
        previous = recent_titles(conn)
    decisions = filter_articles(articles)
    keepers = [decision.article for decision in decisions if decision.status in {"KEEP", "MAYBE"}]
    rejected_count = sum(1 for decision in decisions if decision.status == "REJECT")
    scored = score_articles(keepers, previous, keywords)
    theme_brief = build_theme_brief(scored)
    brief_path, json_path = save_daily_brief(settings.briefs_dir, scored, decisions, theme_brief)
    logger.info("Rejected %s articles", rejected_count)
    logger.info("Selected theme: %s", theme_brief.selected_theme)
    logger.info("Brief saved to %s", brief_path)
    print(f"Brief saved: {brief_path}")
    print(f"Brief JSON saved: {json_path}")
    return 0


def generate_command(settings: Settings) -> int:
    logger = setup_logger(settings.log_dir)
    brief = load_latest_brief(settings.briefs_dir)
    if settings.mock_openai or not settings.openai_api_key:
        logger.warning("Using mock generation. Output is for workflow testing.")

    post_text = _generate_post_with_quality_retry(settings, brief, logger)
    image_prompt = build_image_prompt_from_brief(brief)
    topic = _topic_from_brief_payload(brief)
    image_path = generate_image(
        image_prompt,
        topic,
        settings.images_dir,
        settings.openai_api_key,
        settings.mock_openai,
    )
    with connect(settings.database_path) as conn:
        draft = save_draft(
            conn,
            settings.post_mode,
            brief["selected_theme"],
            brief["source_urls"][0] if brief.get("source_urls") else "",
            post_text,
            str(image_path),
        )
    draft_file = settings.drafts_dir / f"draft-{draft.id}.md"
    settings.drafts_dir.mkdir(parents=True, exist_ok=True)
    draft_file.write_text(
        _render_draft_markdown(draft.id, settings.post_mode, brief, post_text, image_path),
        encoding="utf-8",
    )
    logger.info("Generated post character count: %s", len(post_text))
    logger.info("Image file path: %s", image_path)
    print(f"Draft saved: {draft_file}")
    print(f"Image saved: {image_path}")
    if settings.post_mode == "review":
        print("Authorize LinkedIn before approving: python main.py linkedin-auth")
        webbrowser.open(f"http://{settings.review_host}:{settings.review_port}/")
        run_review_server(settings, draft.id)
    if settings.post_mode == "auto":
        post_id = publish_draft(settings, str(draft.id))
        print(f"Published LinkedIn post: {post_id or 'created'}")
    return 0


def run_once(settings: Settings) -> int:
    if settings.post_mode not in {"draft", "review", "auto"}:
        raise ValueError("POST_MODE must be draft, review, or auto.")
    collect_command(settings)
    brief_command(settings)
    return generate_command(settings)


def _generate_post_with_quality_retry(settings: Settings, brief: dict, logger) -> str:
    attempts = 2 if settings.openai_api_key and not settings.mock_openai else 1
    post_text = ""
    for attempt in range(attempts):
        post_text = write_post_from_brief(
            brief,
            settings.openai_api_key,
            settings.post_max_chars,
            settings.mock_openai,
        )
        result = check_post_quality(post_text, settings.post_max_chars)
        if result.passed:
            return post_text
        logger.warning("Post quality check failed on attempt %s: %s", attempt + 1, result.issues)
    return post_text


def _topic_from_brief_payload(brief: dict) -> ScoredTopic:
    first = brief["supporting_topics"][0]
    article = Article(**first["article"])
    return ScoredTopic(article, 1, 1, 1, 1, 1, 1, first.get("score", 1), first.get("rationale", ""))


def _render_draft_markdown(
    draft_id: int,
    mode: str,
    brief: dict,
    post_text: str,
    image_path,
) -> str:
    return "\n".join(
        [
            f"# LinkedIn Draft {draft_id}",
            "",
            "Status: draft",
            f"Mode: {mode}",
            f"Theme: {brief['selected_theme']}",
            f"Image: {image_path}",
            "",
            "## Post",
            "",
            post_text,
            "",
        ]
    )


def linkedin_auth(settings: Settings) -> int:
    run_linkedin_auth(settings)
    return 0


def serve_review(settings: Settings) -> int:
    with connect(settings.database_path) as conn:
        draft = latest_draft(conn)
    if not draft:
        raise RuntimeError("No draft exists yet. Run the agent once first.")
    run_review_server(settings, draft.id)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily LinkedIn CTV content agent.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("collect")
    subparsers.add_parser("brief")
    subparsers.add_parser("generate")
    subparsers.add_parser("run-once")
    subparsers.add_parser("run-daily")
    subparsers.add_parser("linkedin-auth")
    subparsers.add_parser("review")
    publish_parser = subparsers.add_parser("publish")
    publish_parser.add_argument("--draft-id", default="latest")

    args = parser.parse_args()
    settings = load_settings()

    try:
        if args.command == "collect":
            return collect_command(settings)
        if args.command == "brief":
            return brief_command(settings)
        if args.command == "generate":
            return generate_command(settings)
        if args.command == "run-once":
            return run_once(settings)
        if args.command == "run-daily":
            start_scheduler(settings, lambda: run_once(settings))
            return 0
        if args.command == "linkedin-auth":
            return linkedin_auth(settings)
        if args.command == "publish":
            post_id = publish_draft(settings, args.draft_id)
            print(f"Published LinkedIn post: {post_id or 'created'}")
            return 0
        if args.command == "review":
            return serve_review(settings)
    except LinkedInError as exc:
        print(f"LinkedIn error: {exc}")
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
