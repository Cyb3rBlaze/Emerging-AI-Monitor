import logging
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.arxiv_connector import ArxivClient, build_arxiv_search_query
from app.models.raw_item import RawItem
from app.models.source import Source
from app.services.x_connector import XClient

logger = logging.getLogger(__name__)

DEFAULT_MAX_TOTAL = 100
X_SNOWFLAKE_EPOCH_MS = 1288834974657
X_RECENT_SEARCH_WINDOW = timedelta(days=7)


def _x_cursor_created_at(cursor: str | None) -> datetime | None:
    if not cursor:
        return None
    try:
        cursor_value = int(cursor)
    except (TypeError, ValueError):
        return None
    created_at_ms = (cursor_value >> 22) + X_SNOWFLAKE_EPOCH_MS
    return datetime.fromtimestamp(created_at_ms / 1000, tz=timezone.utc)


def _is_stale_x_recent_search_cursor(cursor: str | None, *, now: datetime | None = None) -> bool:
    created_at = _x_cursor_created_at(cursor)
    if created_at is None:
        return False
    reference_time = now or datetime.now(timezone.utc)
    return created_at <= reference_time - X_RECENT_SEARCH_WINDOW


def _is_invalid_since_id_error(exc: httpx.HTTPStatusError, since_id: str | None) -> bool:
    if not since_id or exc.response is None or exc.response.status_code != 400:
        return False

    body = exc.response.text.lower()
    return "since_id" in body or "invalid request" in body or "invalid" in body


async def ingest_source(source: Source, db: AsyncSession) -> int:
    """Ingest new items from a source. Returns count of new raw items created."""
    if source.source_type in ("x_account", "x_search"):
        return await _ingest_x_source(source, db)
    if source.source_type == "arxiv_query":
        return await _ingest_arxiv_source(source, db)
    else:
        logger.warning(f"Unknown source type: {source.source_type}")
        return 0


def _build_query(source: Source) -> str:
    """Build the search query from source config."""
    if source.source_type == "x_account":
        username = source.config.get("username")
        if not username:
            raise ValueError("x_account source needs 'username' in config")
        query = f"from:{username}"
        keywords = source.config.get("keywords")
        if keywords:
            query = f"{query} ({keywords})"
        return query
    elif source.source_type == "x_search":
        query = source.config.get("query")
        if not query:
            raise ValueError("x_search source needs 'query' in config")
        return query
    elif source.source_type == "arxiv_query":
        query = source.config.get("query")
        if not query:
            raise ValueError("arxiv_query source needs 'query' in config")
        return query
    raise ValueError(f"Unknown source type: {source.source_type}")


async def _ingest_x_source(source: Source, db: AsyncSession) -> int:
    client = XClient()
    try:
        query = _build_query(source)
        max_total = source.config.get("max_total", DEFAULT_MAX_TOTAL)

        logger.info(f"[INGEST] '{source.name}' — query: \"{query}\", max: {max_total}")

        since_id = source.sync_cursor
        if _is_stale_x_recent_search_cursor(since_id):
            created_at = _x_cursor_created_at(since_id)
            logger.info(
                "[INGEST] '%s' — clearing stale X sync cursor %s from %s before recent-search request",
                source.name,
                since_id,
                created_at.isoformat() if created_at else "unknown time",
            )
            source.sync_cursor = None
            since_id = None

        try:
            tweets = await client.search_recent(
                query,
                since_id=since_id,
                max_results=max_total,
            )
        except httpx.HTTPStatusError as exc:
            if not _is_invalid_since_id_error(exc, since_id):
                raise

            logger.warning(
                "[INGEST] '%s' — retrying without stale sync cursor %s after X rejected it",
                source.name,
                since_id,
            )
            source.sync_cursor = None
            tweets = await client.search_recent(
                query,
                since_id=None,
                max_results=max_total,
            )

        logger.info(f"[INGEST] '{source.name}' — fetched {len(tweets)} tweets")

        # Sort by engagement (likes) to prioritize high-signal content
        tweets.sort(
            key=lambda t: t.get("public_metrics", {}).get("like_count", 0),
            reverse=True,
        )

        # Store tweets
        new_count = 0
        newest_id = source.sync_cursor
        for tweet in tweets:
            existing = await db.execute(
                select(RawItem).where(RawItem.external_id == tweet["id"])
            )
            if existing.scalar_one_or_none():
                continue

            raw_item = RawItem(
                source_id=source.id,
                external_id=tweet["id"],
                source_type="x",
                payload=tweet,
            )
            db.add(raw_item)
            new_count += 1

            if not newest_id or tweet["id"] > newest_id:
                newest_id = tweet["id"]

        source.sync_cursor = newest_id
        source.last_synced_at = datetime.now(timezone.utc)
        await db.flush()

        logger.info(
            f"[INGEST] '{source.name}' — ingested {new_count} new items "
            f"({len(tweets)} fetched, {len(tweets) - new_count} dupes skipped)"
        )
        return new_count
    finally:
        await client.close()


async def _ingest_arxiv_source(source: Source, db: AsyncSession) -> int:
    client = ArxivClient()
    try:
        query_info = build_arxiv_search_query(
            source.config.get("query", ""),
            query_mode=source.config.get("query_mode"),
            categories=source.config.get("categories"),
        )
        query = query_info["built_query"]
        max_total = source.config.get("max_total", DEFAULT_MAX_TOTAL)
        sort_by = source.config.get("monitor_sort_by", "submittedDate")

        logger.info(
            "[INGEST] '%s' — arXiv query: raw=\"%s\" built=\"%s\" mode=%s categories=%s max=%s",
            source.name,
            query_info["raw_query"],
            query,
            query_info["query_mode"],
            ",".join(query_info["categories"]) or "-",
            max_total,
        )

        entries = await client.search(
            query,
            max_results=max_total,
            sort_by=sort_by,
            sort_order="descending",
        )
        logger.info(f"[INGEST] '{source.name}' — fetched {len(entries)} arXiv entries")

        cursor = source.sync_cursor
        new_count = 0
        newest_cursor = cursor

        for entry in entries:
            cursor_value = entry.get("published") or entry.get("updated")
            if cursor and cursor_value and cursor_value <= cursor:
                break

            existing = await db.execute(
                select(RawItem).where(RawItem.external_id == entry["id"])
            )
            if existing.scalar_one_or_none():
                continue

            raw_item = RawItem(
                source_id=source.id,
                external_id=entry["id"],
                source_type="arxiv",
                payload={
                    **entry,
                    "_query_meta": {
                        "raw_query": query_info["raw_query"],
                        "built_query": query,
                        "query_mode": query_info["query_mode"],
                        "categories": query_info["categories"],
                    },
                },
            )
            db.add(raw_item)
            new_count += 1

            if cursor_value and (not newest_cursor or cursor_value > newest_cursor):
                newest_cursor = cursor_value

        source.sync_cursor = newest_cursor
        source.last_synced_at = datetime.now(timezone.utc)
        await db.flush()

        logger.info(
            f"[INGEST] '{source.name}' — ingested {new_count} new arXiv items "
            f"({len(entries)} fetched, {len(entries) - new_count} dupes skipped)"
        )
        return new_count
    finally:
        await client.close()
