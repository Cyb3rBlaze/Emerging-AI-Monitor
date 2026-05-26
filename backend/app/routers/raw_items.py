import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.raw_item import RawItem
from app.schemas.raw_item import RawItemRead

router = APIRouter(prefix="/raw-items", tags=["raw-items"])


@router.get("", response_model=list[RawItemRead])
async def list_raw_items(
    source_id: uuid.UUID | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(RawItem).order_by(RawItem.created_at.desc()).limit(limit).offset(offset)
    if source_id:
        stmt = stmt.where(RawItem.source_id == source_id)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{item_id}", response_model=RawItemRead)
async def get_raw_item(item_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    item = await db.get(RawItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Raw item not found")
    return item
