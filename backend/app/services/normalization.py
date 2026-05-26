import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.raw_item import RawItem

logger = logging.getLogger(__name__)


async def normalize_raw_item(raw_item: RawItem, db: AsyncSession) -> Document:
    """Convert a RawItem into a normalized Document."""
    if raw_item.source_type == "x":
        return _normalize_tweet(raw_item)
    if raw_item.source_type == "arxiv":
        return _normalize_arxiv_entry(raw_item)
    raise ValueError(f"Unknown source type: {raw_item.source_type}")


def _normalize_tweet(raw_item: RawItem) -> Document:
    tweet = raw_item.payload
    includes = tweet.get("_includes", {})
    users = {u["id"]: u for u in includes.get("users", [])}

    author_id = tweet.get("author_id")
    author_info = users.get(author_id, {})
    username = author_info.get("username", "unknown")

    published_at = None
    if tweet.get("created_at"):
        published_at = datetime.fromisoformat(tweet["created_at"].replace("Z", "+00:00"))

    return Document(
        raw_item_id=raw_item.id,
        source_id=raw_item.source_id,
        document_type="post",
        title=None,
        content=tweet.get("text", ""),
        author=f"@{username}",
        url=f"https://x.com/{username}/status/{tweet['id']}",
        published_at=published_at,
        metadata_={
            "snapshot_metrics": tweet.get("public_metrics", {}),
            "snapshot_at": datetime.now(timezone.utc).isoformat(),
            "live_metrics": None,
            "live_metrics_at": None,
            "entities": tweet.get("entities", {}),
            "referenced_tweets": tweet.get("referenced_tweets", []),
            "conversation_id": tweet.get("conversation_id"),
            "author_id": author_id,
            "tweet_id": tweet.get("id"),
        },
    )


def _normalize_arxiv_entry(raw_item: RawItem) -> Document:
    entry = raw_item.payload
    authors = entry.get("authors", [])
    author_display = authors[0] if len(authors) == 1 else f"{authors[0]} et al." if authors else None

    published_at = None
    if entry.get("published"):
        published_at = datetime.fromisoformat(entry["published"].replace("Z", "+00:00"))

    return Document(
        raw_item_id=raw_item.id,
        source_id=raw_item.source_id,
        document_type="paper",
        title=entry.get("title"),
        content=entry.get("summary", ""),
        author=author_display,
        url=entry.get("id_url"),
        published_at=published_at,
        metadata_={
            "origin": "arxiv",
            "arxiv_id": entry.get("id"),
            "authors": authors,
            "categories": entry.get("categories", []),
            "primary_category": entry.get("primary_category"),
            "updated_at": entry.get("updated"),
            "pdf_url": entry.get("pdf_url"),
            "comment": entry.get("comment"),
            "journal_ref": entry.get("journal_ref"),
            "doi": entry.get("doi"),
            "query_meta": entry.get("_query_meta"),
        },
    )


async def normalize_pending(source_id, db: AsyncSession) -> int:
    """Normalize all RawItems for a source that don't yet have a Document. Returns count."""
    result = await db.execute(
        select(RawItem)
        .outerjoin(Document, Document.raw_item_id == RawItem.id)
        .where(RawItem.source_id == source_id)
        .where(Document.id.is_(None))
    )
    raw_items = result.scalars().all()

    count = 0
    for raw_item in raw_items:
        doc = await normalize_raw_item(raw_item, db)
        db.add(doc)
        count += 1

    await db.flush()
    logger.info(f"Normalized {count} items for source {source_id}")
    return count
