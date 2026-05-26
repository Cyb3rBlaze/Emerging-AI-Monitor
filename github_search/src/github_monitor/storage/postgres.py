from __future__ import annotations

import json
import os
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from github_monitor.storage.jsonl import read_jsonl


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS repos (
    full_name TEXT PRIMARY KEY,
    html_url TEXT NOT NULL,
    description TEXT,
    primary_language TEXT,
    license TEXT,
    stars INTEGER NOT NULL DEFAULT 0,
    forks INTEGER NOT NULL DEFAULT 0,
    open_issues INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    pushed_at TIMESTAMPTZ,
    first_seen_at DATE,
    last_seen_at DATE,
    query_lanes TEXT[] NOT NULL DEFAULT '{}',
    topics TEXT[] NOT NULL DEFAULT '{}',
    initial_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    substance_score DOUBLE PRECISION,
    final_score DOUBLE PRECISION,
    recommendation TEXT,
    category TEXT,
    is_rejected BOOLEAN NOT NULL DEFAULT FALSE,
    raw JSONB NOT NULL DEFAULT '{}'::jsonb,
    artifacts JSONB NOT NULL DEFAULT '{}'::jsonb,
    review JSONB NOT NULL DEFAULT '{}'::jsonb,
    inserted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    synced_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS repos_last_seen_idx ON repos (last_seen_at DESC);
CREATE INDEX IF NOT EXISTS repos_final_score_idx ON repos (final_score DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS repos_substance_score_idx ON repos (substance_score DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS repos_recommendation_idx ON repos (recommendation);
"""


def init_db(database_url: str | None = None) -> None:
    with _connect(database_url) as conn:
        conn.execute(SCHEMA_SQL)
        conn.commit()


def sync_jsonl_to_postgres(path: Path, database_url: str | None = None) -> int:
    rows = read_jsonl(path)
    with _connect(database_url) as conn:
        for row in rows:
            upsert_repo(conn, row)
        conn.commit()
    return len(rows)


def upsert_repo(conn: Any, row: dict[str, Any]) -> None:
    normalized = _normalize_row(row)
    conn.execute(
        """
        INSERT INTO repos (
            full_name, html_url, description, primary_language, license, stars, forks, open_issues,
            created_at, updated_at, pushed_at, first_seen_at, last_seen_at, query_lanes, topics,
            initial_score, substance_score, final_score, recommendation, category, is_rejected,
            raw, artifacts, review, synced_at
        )
        VALUES (
            %(full_name)s, %(html_url)s, %(description)s, %(primary_language)s, %(license)s,
            %(stars)s, %(forks)s, %(open_issues)s, %(created_at)s, %(updated_at)s, %(pushed_at)s,
            %(first_seen_at)s, %(last_seen_at)s, %(query_lanes)s, %(topics)s, %(initial_score)s,
            %(substance_score)s, %(final_score)s, %(recommendation)s, %(category)s, %(is_rejected)s,
            %(raw)s::jsonb, %(artifacts)s::jsonb, %(review)s::jsonb, %(synced_at)s
        )
        ON CONFLICT (full_name) DO UPDATE SET
            html_url = EXCLUDED.html_url,
            description = EXCLUDED.description,
            primary_language = EXCLUDED.primary_language,
            license = EXCLUDED.license,
            stars = EXCLUDED.stars,
            forks = EXCLUDED.forks,
            open_issues = EXCLUDED.open_issues,
            updated_at = EXCLUDED.updated_at,
            pushed_at = EXCLUDED.pushed_at,
            last_seen_at = EXCLUDED.last_seen_at,
            query_lanes = EXCLUDED.query_lanes,
            topics = EXCLUDED.topics,
            initial_score = EXCLUDED.initial_score,
            substance_score = COALESCE(EXCLUDED.substance_score, repos.substance_score),
            final_score = COALESCE(EXCLUDED.final_score, repos.final_score),
            recommendation = COALESCE(EXCLUDED.recommendation, repos.recommendation),
            category = COALESCE(EXCLUDED.category, repos.category),
            is_rejected = EXCLUDED.is_rejected,
            raw = CASE WHEN EXCLUDED.raw = '{}'::jsonb THEN repos.raw ELSE EXCLUDED.raw END,
            artifacts = CASE WHEN EXCLUDED.artifacts = '{}'::jsonb THEN repos.artifacts ELSE EXCLUDED.artifacts END,
            review = CASE WHEN EXCLUDED.review = '{}'::jsonb THEN repos.review ELSE EXCLUDED.review END,
            synced_at = EXCLUDED.synced_at
        """,
        normalized,
    )


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    review = row if "recommendation" in row and "repo" in row else {}
    full_name = row.get("full_name") or row.get("repo")
    if not full_name:
        raise ValueError("Row is missing full_name/repo")
    return {
        "full_name": full_name,
        "html_url": row.get("html_url") or f"https://github.com/{full_name}",
        "description": row.get("description"),
        "primary_language": row.get("primary_language"),
        "license": row.get("license"),
        "stars": int(row.get("stars") or 0),
        "forks": int(row.get("forks") or 0),
        "open_issues": int(row.get("open_issues") or 0),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        "pushed_at": row.get("pushed_at"),
        "first_seen_at": row.get("first_seen_at"),
        "last_seen_at": row.get("last_seen_at"),
        "query_lanes": list(row.get("query_lanes") or []),
        "topics": list(row.get("topics") or []),
        "initial_score": float(row.get("initial_score") or 0),
        "substance_score": _maybe_float(row.get("substance_score")),
        "final_score": _maybe_float(row.get("final_score")),
        "recommendation": row.get("recommendation"),
        "category": row.get("category"),
        "is_rejected": bool(row.get("is_rejected", False)),
        "raw": _json(row.get("raw") or {}),
        "artifacts": _json(row.get("artifacts") or {}),
        "review": _json(review),
        "synced_at": datetime.now(timezone.utc),
    }


def _connect(database_url: str | None = None) -> Any:
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("Postgres support requires psycopg. Run `pip install -e .` from github_search.") from exc
    return psycopg.connect(database_url or os.environ["DATABASE_URL"])


def _maybe_float(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _json(value: object) -> str:
    if is_dataclass(value):
        value = asdict(value)
    return json.dumps(value, sort_keys=True)
