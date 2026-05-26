import uuid
from datetime import datetime

from pydantic import BaseModel


class SourceCreate(BaseModel):
    source_group_id: uuid.UUID
    name: str
    source_type: str
    config: dict = {}


class SourceUpdate(BaseModel):
    name: str | None = None
    source_group_id: uuid.UUID | None = None
    source_type: str | None = None
    config: dict | None = None
    is_active: bool | None = None


class SourceRead(BaseModel):
    id: uuid.UUID
    source_group_id: uuid.UUID
    name: str
    source_type: str
    config: dict
    is_active: bool
    last_synced_at: datetime | None
    sync_cursor: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ArxivPreviewRequest(BaseModel):
    query: str
    query_mode: str | None = None
    categories: list[str] = []
    limit: int = 5


class ArxivPreviewItem(BaseModel):
    id: str
    title: str
    summary: str
    authors: list[str]
    published: str | None
    categories: list[str]
    url: str | None
    pdf_url: str | None


class ArxivPreviewResponse(BaseModel):
    raw_query: str
    query_mode: str
    categories: list[str]
    built_query: str
    sort_by: str
    items: list[ArxivPreviewItem]
