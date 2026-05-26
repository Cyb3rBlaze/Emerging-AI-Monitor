import uuid
from datetime import datetime

from pydantic import BaseModel


class SourceGroupCreate(BaseModel):
    name: str
    description: str | None = None


class SourceGroupUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None


class SourceGroupRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    is_active: bool
    source_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AnalyzeRequest(BaseModel):
    query: str | None = None
    ignore_history: bool = False


class DailyReportRequest(BaseModel):
    source_group_ids: list[uuid.UUID]
    query: str | None = None
    ignore_history: bool = False
    sync_first: bool = True


class DailyReportLink(BaseModel):
    label: str
    url: str
    link_type: str


class DailyReportFinding(BaseModel):
    id: uuid.UUID
    source_group_id: uuid.UUID
    source_group_name: str
    title: str
    summary: str
    importance: int
    splash_factor: int
    legitimacy_score: int
    status: str
    document_ids: list[uuid.UUID]
    supporting_links: list[DailyReportLink] = []
    metadata_: dict
    created_at: datetime
    updated_at: datetime


class DailyReportGroupResult(BaseModel):
    source_group_id: uuid.UUID
    source_group_name: str
    new_raw_items: int = 0
    new_documents: int = 0
    documents_analyzed: int = 0
    findings_created: int = 0
    findings: list[DailyReportFinding] = []


class DailyReportResponse(BaseModel):
    report_id: uuid.UUID
    saved_report_id: uuid.UUID
    saved_report_pdf_url: str
    saved_report_txt_url: str
    generated_at: datetime
    query: str | None = None
    sync_first: bool
    ignore_history: bool
    source_group_ids: list[uuid.UUID]
    documents_analyzed: int
    findings_created: int
    summary_paragraphs: list[str] = []
    key_links: list[DailyReportLink] = []
    social_post_text: str
    groups: list[DailyReportGroupResult]
    top_findings: list[DailyReportFinding]
