import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
import httpx
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.document import Document
from app.models.finding import Finding
from app.models.daily_report import DailyReport
from app.models.source_group import SourceGroup
from app.models.source import Source
from app.schemas.source_group import (
    AnalyzeRequest,
    DailyReportFinding,
    DailyReportGroupResult,
    DailyReportLink,
    DailyReportRequest,
    DailyReportResponse,
    SourceGroupCreate,
    SourceGroupRead,
    SourceGroupUpdate,
)
from app.services.analysis_service import analyze_source_group
from app.services.ingestion_service import ingest_source
from app.services.metrics_service import rotate_recent_findings
from app.services.normalization import normalize_pending
from app.services.report_pdf_service import (
    generate_report_pdf,
    generate_report_text,
    report_file_path,
    report_filename,
    report_file_url,
    report_text_filename,
    report_text_path,
)

router = APIRouter(prefix="/source-groups", tags=["source-groups"])
logger = logging.getLogger(__name__)


def _human_join(values: list[str]) -> str:
    if not values:
        return ""
    if len(values) == 1:
        return values[0]
    if len(values) == 2:
        return f"{values[0]} and {values[1]}"
    return f"{', '.join(values[:-1])}, and {values[-1]}"


def _clip_text(value: str | None, limit: int = 180) -> str:
    if not value:
        return ""
    cleaned = " ".join(str(value).split())
    if len(cleaned) <= limit:
        return cleaned
    clipped = cleaned[: limit - 3].rsplit(" ", 1)[0].strip()
    return f"{clipped}..."


def _document_link_type(document: Document) -> str:
    if document.document_type == "post":
        return "tweet" if document.url and "x.com/" in document.url else "post"
    if document.document_type == "paper":
        return "paper"
    return "document"


def _document_link_label(document: Document) -> str:
    if document.document_type == "post":
        if document.author:
            return f"Tweet by {document.author}"
        return "Tweet thread"
    if document.document_type == "paper":
        return document.title or "Paper abstract"
    return document.title or f"{document.document_type.title()} source"


def _document_supporting_links(document: Document) -> list[DailyReportLink]:
    metadata = document.metadata_ or {}
    seen_urls: set[str] = set()
    links: list[DailyReportLink] = []

    for label, url, link_type in [
        (_document_link_label(document), document.url, _document_link_type(document)),
        (
            f"PDF: {document.title or metadata.get('arxiv_id') or 'source document'}",
            metadata.get("pdf_url"),
            "pdf",
        ),
    ]:
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        links.append(DailyReportLink(label=label, url=url, link_type=link_type))

    return links


def _collect_key_links(findings: list[DailyReportFinding], *, limit: int = 12) -> list[DailyReportLink]:
    seen_urls: set[str] = set()
    links: list[DailyReportLink] = []
    for finding in findings:
        for link in finding.supporting_links:
            if link.url in seen_urls:
                continue
            seen_urls.add(link.url)
            links.append(link)
            if len(links) >= limit:
                return links
    return links


def _dedupe_links(links: list[DailyReportLink]) -> list[DailyReportLink]:
    seen_urls: set[str] = set()
    deduped: list[DailyReportLink] = []
    for link in links:
        if link.url in seen_urls:
            continue
        seen_urls.add(link.url)
        deduped.append(link)
    return deduped


def _build_summary_paragraphs(
    *,
    source_group_names: list[str],
    documents_analyzed: int,
    findings_created: int,
    groups: list[DailyReportGroupResult],
    top_findings: list[DailyReportFinding],
    query: str | None,
) -> list[str]:
    group_count = len(source_group_names)
    query_clause = f' for the focus query "{query}"' if query else ""

    if not top_findings:
        return [
            (
                f"This report reviewed {documents_analyzed} documents across {group_count} "
                f"source groups{query_clause}, covering {_human_join(source_group_names)}."
            ),
            (
                "No new findings cleared the report threshold this run, so the result is best "
                "read as a fresh checkpoint on source activity rather than a signal-heavy update."
            ),
        ]

    leading_titles = [f'"{finding.title}"' for finding in top_findings[:3]]
    active_groups = sorted(
        groups,
        key=lambda group: (
            group.findings_created,
            group.documents_analyzed,
            group.new_documents,
        ),
        reverse=True,
    )
    active_group_bits = [
        f"{group.source_group_name} ({group.findings_created} findings from {group.documents_analyzed} docs)"
        for group in active_groups[:2]
        if group.findings_created or group.documents_analyzed
    ]
    high_importance = sum(1 for finding in top_findings if finding.importance >= 8)
    strong_consensus = sum(
        1
        for finding in top_findings
        if finding.splash_factor >= 7 and finding.legitimacy_score >= 7
    )

    unique_links = {
        (link.url, link.link_type)
        for finding in top_findings
        for link in finding.supporting_links
    }
    social_links = sum(
        1
        for _, link_type in unique_links
        if link_type in {"tweet", "post"}
    )
    document_links = len(unique_links) - social_links

    paragraphs = [
        (
            f"This report covers {_human_join(source_group_names)}, analyzing "
            f"{documents_analyzed} documents and surfacing {findings_created} findings"
            f"{query_clause}. The strongest signals centered on {_human_join(leading_titles)}."
        ),
        (
            f"Activity was led by {_human_join(active_group_bits) or _human_join(source_group_names)}. "
            f"{high_importance} findings scored 8/10 or higher on importance, and "
            f"{strong_consensus} combined strong attention with high credibility signals."
        ),
        (
            f"The evidence trail for the top findings includes {social_links} linked posts and "
            f"{document_links} linked documents or paper resources. Direct source links are included "
            "below so you can jump from the summary straight to the original tweets, abstracts, "
            "and PDFs."
        ),
    ]
    return paragraphs


def _build_social_post_text(
    *,
    generated_at: datetime,
    source_group_names: list[str],
    query: str | None,
    top_findings: list[DailyReportFinding],
) -> str:
    date_label = generated_at.strftime("%b %d")
    group_label = _human_join(source_group_names[:3])

    if not top_findings:
        lines = [
            "MAIN POST",
            (
                f"Daily AI update for {date_label}: we monitored {group_label} and did not surface "
                "any new high-signal findings today. This run looked more like a checkpoint than "
                "a major-news cycle."
            ),
        ]
        if query:
            lines.append(f"Focus query: {query}")
        return "\n".join(lines)

    lead_titles = [finding.title for finding in top_findings[:3]]
    main_post_lines = [
        "MAIN POST",
        f"Daily AI update for {date_label}:",
        "",
        *(f"{idx}. {title}" for idx, title in enumerate(lead_titles, start=1)),
        "",
        f"Tracking: {group_label}",
    ]
    if query:
        main_post_lines.append(f"Focus query: {query}")
    main_post_lines.append("")
    main_post_lines.append("Reply posts are below for copy/paste.")

    reply_sections = []
    for idx, finding in enumerate(top_findings[:4], start=1):
        section_lines = [
            "",
            f"REPLY POST {idx}",
            f"{finding.title}",
            _clip_text(finding.summary, 220),
        ]
        for link in finding.supporting_links[:2]:
            section_lines.append(f"{link.label}: {link.url}")
        reply_sections.append("\n".join(section_lines))

    return "\n".join(main_post_lines + reply_sections)


def _report_finding_read(finding: Finding, source_group_name: str) -> DailyReportFinding:
    meta = finding.metadata_ or {}
    return DailyReportFinding(
        id=finding.id,
        source_group_id=finding.source_group_id,
        source_group_name=source_group_name,
        title=finding.title,
        summary=finding.summary,
        importance=finding.importance,
        splash_factor=meta.get("splash_factor", 5),
        legitimacy_score=meta.get("legitimacy_score", 5),
        status=finding.status,
        document_ids=[d.id for d in finding.documents],
        supporting_links=_dedupe_links(
            [
                link
                for document in finding.documents
                for link in _document_supporting_links(document)
            ]
        ),
        metadata_=meta,
        created_at=finding.created_at,
        updated_at=finding.updated_at,
    )


def _report_score(finding: DailyReportFinding) -> int:
    return finding.importance * 3 + finding.splash_factor * 2 + finding.legitimacy_score * 2


async def _sync_source_for_group(source: Source, db: AsyncSession) -> tuple[int, int]:
    try:
        new_raw_items = await ingest_source(source, db)
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code if exc.response is not None else "unknown"
        logger.warning(
            "[REPORT] Skipping source '%s' after upstream ingest failure (%s): %s",
            source.name,
            status_code,
            str(exc),
        )
        return 0, 0
    except Exception as exc:
        logger.exception(
            "[REPORT] Skipping source '%s' after unexpected ingest failure: %s",
            source.name,
            str(exc),
        )
        return 0, 0

    new_documents = await normalize_pending(source.id, db)
    return new_raw_items, new_documents


@router.get("", response_model=list[SourceGroupRead])
async def list_source_groups(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SourceGroup).order_by(SourceGroup.created_at.desc()))
    groups = result.scalars().all()
    reads = []
    for g in groups:
        count_result = await db.execute(
            select(func.count()).where(Source.source_group_id == g.id)
        )
        reads.append(SourceGroupRead(
            id=g.id,
            name=g.name,
            description=g.description,
            is_active=g.is_active,
            source_count=count_result.scalar_one(),
            created_at=g.created_at,
            updated_at=g.updated_at,
        ))
    return reads


@router.get("/{group_id}", response_model=SourceGroupRead)
async def get_source_group(group_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    group = await db.get(SourceGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Source group not found")
    count_result = await db.execute(
        select(func.count()).where(Source.source_group_id == group.id)
    )
    return SourceGroupRead(
        id=group.id,
        name=group.name,
        description=group.description,
        is_active=group.is_active,
        source_count=count_result.scalar_one(),
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


@router.post("", response_model=SourceGroupRead, status_code=201)
async def create_source_group(data: SourceGroupCreate, db: AsyncSession = Depends(get_db)):
    group = SourceGroup(name=data.name, description=data.description)
    db.add(group)
    await db.flush()
    await db.refresh(group)
    return SourceGroupRead(
        id=group.id,
        name=group.name,
        description=group.description,
        is_active=group.is_active,
        source_count=0,
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


@router.patch("/{group_id}", response_model=SourceGroupRead)
async def update_source_group(
    group_id: uuid.UUID, data: SourceGroupUpdate, db: AsyncSession = Depends(get_db)
):
    group = await db.get(SourceGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Source group not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(group, field, value)
    await db.flush()
    await db.refresh(group)
    count_result = await db.execute(
        select(func.count()).where(Source.source_group_id == group.id)
    )
    return SourceGroupRead(
        id=group.id,
        name=group.name,
        description=group.description,
        is_active=group.is_active,
        source_count=count_result.scalar_one(),
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


@router.delete("/{group_id}", status_code=204)
async def delete_source_group(group_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    group = await db.get(SourceGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Source group not found")
    await db.delete(group)


@router.post("/{group_id}/sync")
async def sync_source_group(group_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    group = await db.get(SourceGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Source group not found")
    result = await db.execute(
        select(Source).where(Source.source_group_id == group_id, Source.is_active.is_(True))
    )
    sources = result.scalars().all()
    total_raw = 0
    total_docs = 0
    for source in sources:
        new_raw_items, new_documents = await _sync_source_for_group(source, db)
        total_raw += new_raw_items
        total_docs += new_documents
    return {"sources_synced": len(sources), "new_raw_items": total_raw, "new_documents": total_docs}


@router.post("/{group_id}/analyze")
async def analyze_group(
    group_id: uuid.UUID,
    body: AnalyzeRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    group = await db.get(SourceGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Source group not found")
    query = body.query if body and body.query else None
    ignore_history = body.ignore_history if body else False
    result = await analyze_source_group(
        group_id,
        db,
        user_query=query,
        ignore_history=ignore_history,
    )
    await rotate_recent_findings(db)
    findings = result.findings
    return {
        "findings_created": len(findings),
        "documents_analyzed": result.documents_analyzed,
        "finding_ids": [str(f.id) for f in findings],
    }


@router.post("/report", response_model=DailyReportResponse)
async def generate_daily_report(
    body: DailyReportRequest,
    db: AsyncSession = Depends(get_db),
):
    if not body.source_group_ids:
        raise HTTPException(status_code=400, detail="Select at least one source group")

    unique_group_ids = list(dict.fromkeys(body.source_group_ids))
    result = await db.execute(
        select(SourceGroup).where(SourceGroup.id.in_(unique_group_ids))
    )
    groups = result.scalars().all()
    groups_by_id = {group.id: group for group in groups}
    missing = [group_id for group_id in unique_group_ids if group_id not in groups_by_id]
    if missing:
        raise HTTPException(status_code=404, detail=f"Source group not found: {missing[0]}")

    report_id = uuid.uuid4()
    generated_at = datetime.now(timezone.utc)

    group_results: list[DailyReportGroupResult] = []
    all_findings: list[DailyReportFinding] = []
    total_documents = 0
    total_findings = 0

    for group_id in unique_group_ids:
        group = groups_by_id[group_id]
        new_raw_items = 0
        new_documents = 0

        if body.sync_first:
            sources_result = await db.execute(
                select(Source).where(
                    Source.source_group_id == group_id,
                    Source.is_active.is_(True),
                )
            )
            sources = sources_result.scalars().all()
            for source in sources:
                source_raw_items, source_documents = await _sync_source_for_group(source, db)
                new_raw_items += source_raw_items
                new_documents += source_documents

        analysis_result = await analyze_source_group(
            group_id,
            db,
            user_query=body.query,
            ignore_history=body.ignore_history,
            extra_metadata={
                "report_id": str(report_id),
                "report_generated_at": generated_at.isoformat(),
            },
        )

        findings = [
            _report_finding_read(finding, group.name)
            for finding in analysis_result.findings
        ]
        findings.sort(key=_report_score, reverse=True)

        group_results.append(
            DailyReportGroupResult(
                source_group_id=group.id,
                source_group_name=group.name,
                new_raw_items=new_raw_items,
                new_documents=new_documents,
                documents_analyzed=analysis_result.documents_analyzed,
                findings_created=len(findings),
                findings=findings,
            )
        )
        all_findings.extend(findings)
        total_documents += analysis_result.documents_analyzed
        total_findings += len(findings)

    await rotate_recent_findings(db)
    all_findings.sort(key=_report_score, reverse=True)

    title_date = generated_at.strftime("%Y-%m-%d %H:%M")
    title = f"Daily Report - {title_date}"
    generated_at_iso = generated_at.isoformat()
    file_path = report_file_path(str(report_id), generated_at_iso)
    file_name = report_filename(str(report_id), generated_at_iso)
    text_path = report_text_path(str(report_id), generated_at_iso)
    text_name = report_text_filename(str(report_id), generated_at_iso)
    source_group_names = [groups_by_id[group_id].name for group_id in unique_group_ids]

    group_payload = [group_result.model_dump(mode="json") for group_result in group_results]
    top_findings = all_findings[:20]
    summary_paragraphs = _build_summary_paragraphs(
        source_group_names=source_group_names,
        documents_analyzed=total_documents,
        findings_created=total_findings,
        groups=group_results,
        top_findings=top_findings,
        query=body.query,
    )
    key_links = _collect_key_links(top_findings)
    social_post_text = _build_social_post_text(
        generated_at=generated_at,
        source_group_names=source_group_names,
        query=body.query,
        top_findings=top_findings,
    )
    top_findings_payload = [finding.model_dump(mode="json") for finding in top_findings]
    key_links_payload = [link.model_dump(mode="json") for link in key_links]

    generate_report_pdf(
        file_path,
        title=title,
        generated_at=generated_at_iso,
        query=body.query,
        documents_analyzed=total_documents,
        findings_created=total_findings,
        summary_paragraphs=summary_paragraphs,
        key_links=key_links_payload,
        groups=group_payload,
        top_findings=top_findings_payload,
    )
    generate_report_text(text_path, content=social_post_text)

    saved_report = DailyReport(
        id=report_id,
        title=title,
        pdf_filename=file_name,
        pdf_path=str(file_path),
        source_group_ids=[str(group_id) for group_id in unique_group_ids],
        query=body.query,
        sync_first=body.sync_first,
        ignore_history=body.ignore_history,
        documents_analyzed=total_documents,
        findings_created=total_findings,
        metadata_={
            "source_group_names": source_group_names,
            "summary_paragraphs": summary_paragraphs,
            "key_links": key_links_payload,
            "txt_filename": text_name,
            "social_post_text": social_post_text,
            "groups": group_payload,
            "top_findings": top_findings_payload,
        },
    )
    db.add(saved_report)

    return DailyReportResponse(
        report_id=report_id,
        saved_report_id=report_id,
        saved_report_pdf_url=report_file_url(file_name),
        saved_report_txt_url=report_file_url(text_name),
        generated_at=generated_at,
        query=body.query,
        sync_first=body.sync_first,
        ignore_history=body.ignore_history,
        source_group_ids=unique_group_ids,
        documents_analyzed=total_documents,
        findings_created=total_findings,
        summary_paragraphs=summary_paragraphs,
        key_links=key_links,
        social_post_text=social_post_text,
        groups=group_results,
        top_findings=top_findings,
    )
