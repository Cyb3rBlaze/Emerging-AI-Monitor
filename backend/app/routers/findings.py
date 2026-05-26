import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.finding import Finding
from app.models.finding_metric import FindingMetric
from app.schemas.finding import FindingRead, FindingUpdateStatus
from app.services.enrich_service import enrich_finding_docs
from app.services.metrics_service import collect_finding_metrics

router = APIRouter(prefix="/findings", tags=["findings"])


def _to_read(finding: Finding) -> FindingRead:
    meta = finding.metadata_ or {}
    return FindingRead(
        id=finding.id,
        source_group_id=finding.source_group_id,
        title=finding.title,
        summary=finding.summary,
        importance=finding.importance,
        splash_factor=meta.get("splash_factor", 5),
        legitimacy_score=meta.get("legitimacy_score", 5),
        status=finding.status,
        metadata_=meta,
        created_at=finding.created_at,
        updated_at=finding.updated_at,
        document_ids=[d.id for d in finding.documents],
        manually_watched=finding.manually_watched,
        is_recent=finding.is_recent,
    )


@router.get("", response_model=list[FindingRead])
async def list_findings(
    source_group_id: uuid.UUID | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    composite = (
        Finding.importance * 3
        + text(
            "COALESCE((metadata->>'splash_factor')::int, 5) * 2"
        )
        + text(
            "COALESCE((metadata->>'legitimacy_score')::int, 5) * 2"
        )
    )
    stmt = (
        select(Finding)
        .options(selectinload(Finding.documents))
        .order_by(Finding.created_at.desc(), composite.desc())
        .limit(limit)
        .offset(offset)
    )
    if source_group_id:
        stmt = stmt.where(
            Finding.source_group_id == source_group_id
        )
    if status:
        stmt = stmt.where(Finding.status == status)
    result = await db.execute(stmt)
    return [_to_read(f) for f in result.scalars().all()]


@router.get("/watched/list")
async def list_watched_findings(
    db: AsyncSession = Depends(get_db),
):
    """All findings being tracked: manually watched OR is_recent."""
    result = await db.execute(
        select(Finding)
        .options(selectinload(Finding.documents))
        .where(or_(
            Finding.manually_watched.is_(True),
            Finding.is_recent.is_(True),
        ))
        .order_by(Finding.created_at.desc())
    )
    return [_to_read(f) for f in result.scalars().all()]


async def _get_finding(
    finding_id: uuid.UUID, db: AsyncSession
) -> Finding | None:
    result = await db.execute(
        select(Finding)
        .options(selectinload(Finding.documents))
        .where(Finding.id == finding_id)
    )
    return result.scalar_one_or_none()


@router.get("/{finding_id}", response_model=FindingRead)
async def get_finding(
    finding_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    finding = await _get_finding(finding_id, db)
    if not finding:
        raise HTTPException(404, "Finding not found")
    return _to_read(finding)


@router.patch("/{finding_id}/status", response_model=FindingRead)
async def update_finding_status(
    finding_id: uuid.UUID,
    data: FindingUpdateStatus,
    db: AsyncSession = Depends(get_db),
):
    finding = await _get_finding(finding_id, db)
    if not finding:
        raise HTTPException(404, "Finding not found")
    finding.status = data.status
    await db.flush()
    await db.refresh(finding)
    finding = await _get_finding(finding_id, db)
    return _to_read(finding)


@router.patch("/{finding_id}/watch")
async def toggle_watch(
    finding_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    finding = await _get_finding(finding_id, db)
    if not finding:
        raise HTTPException(404, "Finding not found")
    finding.manually_watched = not finding.manually_watched
    await db.flush()
    await db.refresh(finding)
    return {"manually_watched": finding.manually_watched}


@router.post("/{finding_id}/enrich")
async def enrich_finding(
    finding_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    finding = await _get_finding(finding_id, db)
    if not finding:
        raise HTTPException(404, "Finding not found")
    added = await enrich_finding_docs(finding, db)
    return {
        "added": added,
        "total_docs": len(finding.documents),
    }


@router.post("/{finding_id}/pull-metrics")
async def pull_metrics(
    finding_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    finding = await _get_finding(finding_id, db)
    if not finding:
        raise HTTPException(404, "Finding not found")
    metric = await collect_finding_metrics(finding, db)
    if not metric:
        raise HTTPException(400, "No metrics could be collected")
    return {
        "wes": metric.wes,
        "reach": metric.reach,
        "breakdown": metric.breakdown,
        "doc_count": metric.doc_count,
        "timestamp": metric.timestamp.isoformat(),
    }


@router.get("/{finding_id}/metrics")
async def get_finding_metrics(
    finding_id: uuid.UUID,
    limit: int = Query(168, le=1000),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(FindingMetric)
        .where(FindingMetric.finding_id == finding_id)
        .order_by(FindingMetric.timestamp.asc())
        .limit(limit)
    )
    metrics = result.scalars().all()
    return [
        {
            "timestamp": m.timestamp.isoformat(),
            "wes": m.wes,
            "reach": m.reach,
            "breakdown": m.breakdown,
            "doc_count": m.doc_count,
        }
        for m in metrics
    ]
