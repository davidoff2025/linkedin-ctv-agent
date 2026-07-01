from __future__ import annotations

import sqlite3
from json import dumps, loads
from pathlib import Path

from app.storage.models import Article, Draft
from app.utils.text_utils import stable_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT NOT NULL UNIQUE,
  url_hash TEXT NOT NULL,
  title TEXT NOT NULL,
  source TEXT NOT NULL,
  published_at TEXT NOT NULL,
  summary TEXT NOT NULL,
  keyword TEXT NOT NULL,
  snippet TEXT NOT NULL DEFAULT '',
  topic_tags TEXT NOT NULL DEFAULT '[]',
  source_quality_score INTEGER NOT NULL DEFAULT 5,
  collection_method TEXT NOT NULL DEFAULT 'unknown',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS drafts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  mode TEXT NOT NULL,
  topic_title TEXT NOT NULL,
  topic_url TEXT NOT NULL,
  post_text TEXT NOT NULL,
  image_path TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft'
);

CREATE TABLE IF NOT EXISTS linkedin_tokens (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  access_token TEXT NOT NULL,
  expires_at INTEGER,
  person_urn TEXT,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(articles)").fetchall()}
    migrations = {
        "snippet": "ALTER TABLE articles ADD COLUMN snippet TEXT NOT NULL DEFAULT ''",
        "topic_tags": "ALTER TABLE articles ADD COLUMN topic_tags TEXT NOT NULL DEFAULT '[]'",
        "source_quality_score": (
            "ALTER TABLE articles ADD COLUMN source_quality_score INTEGER NOT NULL DEFAULT 5"
        ),
        "collection_method": (
            "ALTER TABLE articles ADD COLUMN collection_method TEXT NOT NULL DEFAULT 'unknown'"
        ),
    }
    for column, sql in migrations.items():
        if column not in columns:
            conn.execute(sql)
    conn.commit()


def save_articles(conn: sqlite3.Connection, articles: list[Article]) -> int:
    count = 0
    for article in articles:
        try:
            conn.execute(
                """
                INSERT INTO articles
                  (
                    url, url_hash, title, source, published_at, summary, keyword,
                    snippet, topic_tags, source_quality_score, collection_method
                  )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    article.url,
                    stable_hash(article.url),
                    article.title,
                    article.source,
                    article.published_at,
                    article.summary,
                    article.keyword,
                    article.snippet or article.summary,
                    dumps(list(article.topic_tags)),
                    article.source_quality_score,
                    article.collection_method,
                ),
            )
            count += 1
        except sqlite3.IntegrityError:
            continue
    conn.commit()
    return count


def recent_titles(conn: sqlite3.Connection, limit: int = 200) -> list[str]:
    rows = conn.execute(
        "SELECT title FROM articles ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [row["title"] for row in rows]


def load_recent_articles(conn: sqlite3.Connection, limit: int = 500) -> list[Article]:
    rows = conn.execute(
        "SELECT * FROM articles ORDER BY published_at DESC, created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [_row_to_article(row) for row in rows]


def _row_to_article(row: sqlite3.Row) -> Article:
    try:
        topic_tags = tuple(loads(row["topic_tags"] or "[]"))
    except ValueError:
        topic_tags = ()
    return Article(
        title=row["title"],
        url=row["url"],
        source=row["source"],
        published_at=row["published_at"],
        summary=row["summary"],
        keyword=row["keyword"],
        snippet=row["snippet"],
        topic_tags=topic_tags,
        source_quality_score=row["source_quality_score"],
        collection_method=row["collection_method"],
    )


def save_draft(
    conn: sqlite3.Connection,
    mode: str,
    topic_title: str,
    topic_url: str,
    post_text: str,
    image_path: str,
) -> Draft:
    cursor = conn.execute(
        """
        INSERT INTO drafts (mode, topic_title, topic_url, post_text, image_path)
        VALUES (?, ?, ?, ?, ?)
        """,
        (mode, topic_title, topic_url, post_text, image_path),
    )
    conn.commit()
    draft_id = int(cursor.lastrowid)
    return get_draft(conn, draft_id)


def get_draft(conn: sqlite3.Connection, draft_id: int) -> Draft:
    row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    if not row:
        raise FileNotFoundError(f"Draft {draft_id} was not found.")
    return Draft(**dict(row))


def latest_draft(conn: sqlite3.Connection) -> Draft | None:
    row = conn.execute("SELECT * FROM drafts ORDER BY created_at DESC LIMIT 1").fetchone()
    return Draft(**dict(row)) if row else None


def mark_draft_status(conn: sqlite3.Connection, draft_id: int, status: str) -> None:
    conn.execute("UPDATE drafts SET status = ? WHERE id = ?", (status, draft_id))
    conn.commit()
