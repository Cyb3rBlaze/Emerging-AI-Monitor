import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.source import Source
from app.schemas.source import (
    ArxivPreviewItem,
    ArxivPreviewRequest,
    ArxivPreviewResponse,
    SourceCreate,
    SourceRead,
    SourceUpdate,
)
from app.services.arxiv_connector import ArxivClient, build_arxiv_search_query
from app.services.ingestion_service import ingest_source
from app.services.normalization import normalize_pending

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=list[SourceRead])
async def list_sources(
    source_group_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Source).order_by(Source.created_at.desc())
    if source_group_id:
        stmt = stmt.where(Source.source_group_id == source_group_id)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{source_id}", response_model=SourceRead)
async def get_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    source = await db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.post("", response_model=SourceRead, status_code=201)
async def create_source(data: SourceCreate, db: AsyncSession = Depends(get_db)):
    source = Source(**data.model_dump())
    db.add(source)
    await db.flush()
    await db.refresh(source)
    return source


@router.patch("/{source_id}", response_model=SourceRead)
async def update_source(
    source_id: uuid.UUID, data: SourceUpdate, db: AsyncSession = Depends(get_db)
):
    source = await db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    await db.flush()
    await db.refresh(source)
    return source


@router.delete("/{source_id}", status_code=204)
async def delete_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    source = await db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    await db.delete(source)


@router.post("/arxiv/preview", response_model=ArxivPreviewResponse)
async def preview_arxiv_query(body: ArxivPreviewRequest):
    query_info = build_arxiv_search_query(
        body.query,
        query_mode=body.query_mode,
        categories=body.categories,
    )
    if not query_info["built_query"]:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    client = ArxivClient()
    try:
        entries = await client.search(
            query_info["built_query"],
            max_results=min(max(body.limit, 1), 10),
            sort_by="relevance",
            sort_order="descending",
        )
    finally:
        await client.close()

    return ArxivPreviewResponse(
        raw_query=query_info["raw_query"],
        query_mode=query_info["query_mode"],
        categories=query_info["categories"],
        built_query=query_info["built_query"],
        sort_by="relevance",
        items=[
            ArxivPreviewItem(
                id=entry["id"],
                title=entry["title"],
                summary=entry["summary"],
                authors=entry.get("authors", []),
                published=entry.get("published"),
                categories=entry.get("categories", []),
                url=entry.get("id_url"),
                pdf_url=entry.get("pdf_url"),
            )
            for entry in entries
        ],
    )


@router.post("/{source_id}/sync")
async def sync_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    source = await db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    new_items = await ingest_source(source, db)
    normalized = await normalize_pending(source.id, db)
    return {"new_raw_items": new_items, "new_documents": normalized}
