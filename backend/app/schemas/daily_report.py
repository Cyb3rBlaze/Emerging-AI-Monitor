import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.source_group import DailyReportLink


class DailyReportRead(BaseModel):
    id: uuid.UUID
    title: str
    pdf_filename: str
    pdf_url: str
    txt_filename: str | None = None
    txt_url: str | None = None
    source_group_ids: list[str]
    source_group_names: list[str]
    query: str | None
    sync_first: bool
    ignore_history: bool
    documents_analyzed: int
    findings_created: int
    summary_paragraphs: list[str] = []
    key_links: list[DailyReportLink] = []
    social_post_text: str | None = None
    metadata_: dict
    created_at: datetime
    updated_at: datetime


class DailyReportListItem(BaseModel):
    id: uuid.UUID
    title: str
    pdf_filename: str
    pdf_url: str
    txt_filename: str | None = None
    txt_url: str | None = None
    source_group_names: list[str]
    query: str | None
    documents_analyzed: int
    findings_created: int
    created_at: datetime
