import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.daily_report import DailyReport
from app.schemas.daily_report import DailyReportListItem, DailyReportRead
from app.services.report_pdf_service import report_file_url

router = APIRouter(prefix="/daily-reports", tags=["daily-reports"])


def _to_read(report: DailyReport) -> DailyReportRead:
    meta = report.metadata_ or {}
    txt_filename = meta.get("txt_filename")
    return DailyReportRead(
        id=report.id,
        title=report.title,
        pdf_filename=report.pdf_filename,
        pdf_url=report_file_url(report.pdf_filename),
        txt_filename=txt_filename,
        txt_url=report_file_url(txt_filename) if txt_filename else None,
        source_group_ids=report.source_group_ids or [],
        source_group_names=meta.get("source_group_names", []),
        query=report.query,
        sync_first=report.sync_first,
        ignore_history=report.ignore_history,
        documents_analyzed=report.documents_analyzed,
        findings_created=report.findings_created,
        summary_paragraphs=meta.get("summary_paragraphs", []),
        key_links=meta.get("key_links", []),
        social_post_text=meta.get("social_post_text"),
        metadata_=meta,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


def _to_list_item(report: DailyReport) -> DailyReportListItem:
    meta = report.metadata_ or {}
    txt_filename = meta.get("txt_filename")
    return DailyReportListItem(
        id=report.id,
        title=report.title,
        pdf_filename=report.pdf_filename,
        pdf_url=report_file_url(report.pdf_filename),
        txt_filename=txt_filename,
        txt_url=report_file_url(txt_filename) if txt_filename else None,
        source_group_names=meta.get("source_group_names", []),
        query=report.query,
        documents_analyzed=report.documents_analyzed,
        findings_created=report.findings_created,
        created_at=report.created_at,
    )


@router.get("", response_model=list[DailyReportListItem])
async def list_daily_reports(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(DailyReport).order_by(DailyReport.created_at.desc()))
    reports = result.scalars().all()
    return [_to_list_item(report) for report in reports]


@router.get("/{report_id}", response_model=DailyReportRead)
async def get_daily_report(report_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    report = await db.get(DailyReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Daily report not found")
    return _to_read(report)
