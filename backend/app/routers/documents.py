import asyncio
import uuid
from datetime import datetime, timezone
from functools import partial

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.document import Document
from app.models.source import Source
from app.models.source_group import SourceGroup
from app.schemas.document import DocumentRead
from app.services.x_connector import XClient

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("")
async def list_documents(
    source_id: uuid.UUID | None = Query(None),
    search: str | None = Query(None),
    after: str | None = Query(None),
    before: str | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Document).order_by(Document.published_at.desc())
    count_stmt = select(func.count()).select_from(Document)

    if source_id:
        stmt = stmt.where(Document.source_id == source_id)
        count_stmt = count_stmt.where(Document.source_id == source_id)
    if search:
        pattern = f"%{search}%"
        condition = Document.content.ilike(pattern) | Document.author.ilike(pattern)
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)
    if after:
        stmt = stmt.where(Document.published_at >= after)
        count_stmt = count_stmt.where(Document.published_at >= after)
    if before:
        stmt = stmt.where(Document.published_at <= before)
        count_stmt = count_stmt.where(Document.published_at <= before)

    total = (await db.execute(count_stmt)).scalar_one()
    result = await db.execute(stmt.limit(limit).offset(offset))
    docs = result.scalars().all()

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "items": [DocumentRead.model_validate(d) for d in docs],
    }


@router.get("/stats")
async def document_stats(db: AsyncSession = Depends(get_db)):
    total = await db.execute(select(func.count()).select_from(Document))
    by_type = await db.execute(
        select(Document.document_type, func.count())
        .group_by(Document.document_type)
    )
    by_source = await db.execute(
        select(Source.name, func.count())
        .join(Document, Document.source_id == Source.id)
        .group_by(Source.name)
        .order_by(func.count().desc())
    )
    by_group = await db.execute(
        select(SourceGroup.name, func.count())
        .join(Source, Source.source_group_id == SourceGroup.id)
        .join(Document, Document.source_id == Source.id)
        .group_by(SourceGroup.name)
        .order_by(func.count().desc())
    )
    oldest = await db.execute(
        select(func.min(Document.published_at))
    )
    newest = await db.execute(
        select(func.max(Document.published_at))
    )
    unique_authors = await db.execute(
        select(func.count(func.distinct(Document.author)))
    )
    return {
        "total": total.scalar_one(),
        "by_type": dict(by_type.all()),
        "by_source": dict(by_source.all()),
        "by_group": dict(by_group.all()),
        "unique_authors": unique_authors.scalar_one(),
        "oldest": oldest.scalar_one(),
        "newest": newest.scalar_one(),
    }


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("/{document_id}/refresh")
async def refresh_document_metrics(
    document_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    """Fetch live metrics from X API and update the document."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    tweet_id = (doc.metadata_ or {}).get("tweet_id")
    # Fallback: extract tweet ID from URL (https://x.com/user/status/123456)
    if not tweet_id and doc.url:
        parts = doc.url.rstrip("/").split("/")
        if len(parts) >= 2 and parts[-2] == "status":
            tweet_id = parts[-1]
    if not tweet_id:
        raise HTTPException(status_code=400, detail="Cannot determine tweet ID")

    client = XClient()
    try:
        tweet_data = await client.get_tweet(tweet_id)
    finally:
        await client.close()

    if not tweet_data or "public_metrics" not in tweet_data:
        raise HTTPException(status_code=502, detail="Failed to fetch metrics from X API")

    live_metrics = tweet_data["public_metrics"]
    now = datetime.now(timezone.utc).isoformat()

    doc.metadata_ = {
        **doc.metadata_,
        "live_metrics": live_metrics,
        "live_metrics_at": now,
    }
    await db.flush()
    await db.refresh(doc)

    return DocumentRead.model_validate(doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await db.delete(doc)
