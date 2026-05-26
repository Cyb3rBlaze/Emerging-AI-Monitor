import asyncio
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import partial

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.document import Document
from app.models.finding import Finding
from app.models.source import Source
from app.models.source_group import SourceGroup

logger = logging.getLogger(__name__)

BATCH_SIZE = 50  # docs per analysis call (context budget)
MAX_HISTORY_FINDINGS = 30  # how many past findings to include as context

SYSTEM_PROMPT = """\
You are an expert analyst monitoring emerging technology developments across X/Twitter and arXiv preprints.

Your job is to analyze a batch of recent documents from a source group and identify \
the highest-signal findings — things that matter, are novel, or indicate a shift.

You will be provided with a HISTORICAL FINDINGS LOG from previous analysis sessions. \
Use this to:
- Avoid duplicating findings that were already reported
- Note when a new development is a continuation or escalation of a previous finding
- Identify when a previously reported trend has changed direction
- Reference prior findings by title when relevant (e.g. "Building on the earlier finding about X...")

For each finding you produce, you must compute two scores:

1. **splash_factor** (1-10): How much attention and engagement this got. For social posts, \
use likes, retweets, quotes, bookmarks, and impressions when available. For arXiv papers, \
use any evidence of attention if provided, otherwise score conservatively based on how likely \
this is to draw serious community attention.

2. **legitimacy_score** (1-10): How credible and accurate the claim appears. \
Consider: Is the author a known expert? Are there referenced sources (papers, \
official announcements, links)? Does the claim match known facts? \
Extraordinary claims without evidence = low legitimacy. \
Well-sourced announcements from official accounts score high. \
For arXiv papers, remember they are preprints and not peer reviewed.

Return your analysis as a JSON array of findings. Each finding must have:
- "title": short headline (under 80 chars)
- "summary": 2-3 sentence explanation of why this matters. Reference prior findings if this is a continuation or update.
- "importance": 1-10 overall importance score
- "splash_factor": 1-10 as described above
- "legitimacy_score": 1-10 as described above
- "document_indices": array of 0-based indices into the NEW DOCUMENTS list that support this finding

CRITICAL RULES:
- Group ALL documents about the same topic/event into ONE finding. Multiple posts or papers \
about the same story = one finding with multiple document_indices, NOT separate findings.
- If you see a FINDINGS FROM EARLIER BATCHES section, do NOT repeat any finding that \
covers the same topic. Only produce NEW findings about topics not already covered.
- If a USER QUERY is provided, it acts as a HARD FILTER. Every single finding you return \
MUST be directly and specifically about that query topic. A finding is only relevant if \
removing the query topic would make the finding meaningless. Tangential or loosely related \
findings must be excluded. When in doubt, exclude it. Return [] if nothing directly matches.
- Return ONLY the JSON array, no other text. If there are no noteworthy NEW findings, return [].
"""


@dataclass
class AnalysisRunResult:
    findings: list[Finding]
    documents_analyzed: int


def _build_history_section(past_findings: list[Finding]) -> str:
    """Build a summary of past findings grouped by analysis session."""
    if not past_findings:
        return "No previous findings on record.\n"

    parts = []
    current_session = None
    for f in past_findings:
        meta = f.metadata_ or {}
        session_id = meta.get("session_id", "unknown")
        session_ts = meta.get("analyzed_at", str(f.created_at))

        if session_id != current_session:
            current_session = session_id
            parts.append(f"\n--- Session: {session_ts} ---")

        splash = meta.get("splash_factor", "?")
        legit = meta.get("legitimacy_score", "?")
        parts.append(
            f"  [{f.importance}/10 importance, "
            f"{splash}/10 splash, {legit}/10 legitimacy] "
            f"{f.title}"
        )
        parts.append(f"    {f.summary}")
        if meta.get("user_query"):
            parts.append(f"    (query: {meta['user_query']})")

    return "\n".join(parts)


def _build_user_prompt(
    documents: list[Document],
    source_group: SourceGroup,
    history_section: str,
    user_query: str | None = None,
    batch_num: int | None = None,
    total_batches: int | None = None,
    earlier_batch_findings: list[dict] | None = None,
) -> str:
    parts = []
    parts.append(f"Source group: {source_group.name}")
    if source_group.description:
        parts.append(f"Description: {source_group.description}")
    parts.append(f"New documents in this batch: {len(documents)}")
    if batch_num and total_batches:
        parts.append(f"Batch {batch_num} of {total_batches}")
    parts.append("")

    if user_query:
        parts.append(f"USER QUERY: {user_query}")
        parts.append(
            "HARD FILTER ACTIVE. Every finding MUST be specifically about: "
            f"\"{user_query}\". "
            "Ask yourself for each finding: 'Is this primarily about "
            f"{user_query}?' If the answer is no, or only tangentially, "
            "do NOT include it. A finding about a new model's general "
            "capabilities is NOT a finding about efficiency/memory/speed "
            "unless the finding is specifically about efficiency/memory/speed "
            "improvements. Return [] if nothing directly matches."
        )
        parts.append("")
    else:
        parts.append(
            "Find the most important emerging technology developments. "
            "Focus on novel breakthroughs, significant announcements, "
            "and high-signal information."
        )
        parts.append("")

    # Historical context
    parts.append("=== HISTORICAL FINDINGS LOG ===")
    parts.append(history_section)
    parts.append("")

    # Earlier batch findings (from this same session)
    if earlier_batch_findings:
        parts.append("=== FINDINGS FROM EARLIER BATCHES (this session) ===")
        parts.append("DO NOT repeat these. Only produce findings about NEW topics.")
        for ef in earlier_batch_findings:
            parts.append(f"  - {ef.get('title', 'Untitled')}: {ef.get('summary', '')[:150]}")
        parts.append("")

    # New documents
    parts.append("=== NEW DOCUMENTS TO ANALYZE ===")
    for i, doc in enumerate(documents):
        metadata = doc.metadata_ or {}
        metrics = metadata.get("snapshot_metrics") or metadata.get("public_metrics", {})
        if metrics:
            metrics_str = (
                f"likes={metrics.get('like_count', 0)}, "
                f"retweets={metrics.get('retweet_count', 0)}, "
                f"quotes={metrics.get('quote_count', 0)}, "
                f"replies={metrics.get('reply_count', 0)}, "
                f"bookmarks={metrics.get('bookmark_count', 0)}, "
                f"impressions={metrics.get('impression_count', 0)}"
            )
        else:
            metrics_str = "No engagement metrics available"

        parts.append(f"\n[{i}] Type: {doc.document_type}")
        if doc.title:
            parts.append(f"Title: {doc.title}")
        parts.append(f"Author: {doc.author}")
        parts.append(f"Published: {doc.published_at}")
        parts.append(f"Metrics: {metrics_str}")
        categories = metadata.get("categories")
        if categories:
            parts.append(f"Categories: {', '.join(categories)}")
        parts.append(f"Content: {doc.content}")
        if doc.url:
            parts.append(f"URL: {doc.url}")

    return "\n".join(parts)


def _parse_response(response_text: str) -> list[dict]:
    """Parse the model JSON response, handling markdown code blocks."""
    text = response_text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text[:-3].strip()
    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        logger.error(f"Failed to parse analysis response: {text[:200]}")
    return []


async def _get_historical_findings(
    source_group_id: uuid.UUID, db: AsyncSession
) -> list[Finding]:
    """Fetch recent past findings for this group, ordered by session."""
    result = await db.execute(
        select(Finding)
        .where(Finding.source_group_id == source_group_id)
        .order_by(Finding.created_at.desc())
        .limit(MAX_HISTORY_FINDINGS)
    )
    findings = list(result.scalars().all())
    findings.reverse()  # oldest first for chronological log
    return findings


def _extract_openai_output_text(payload: dict) -> str:
    """Flatten text output from a Responses API payload."""
    collected: list[str] = []
    for item in payload.get("output", []):
        if item.get("type") != "message":
            continue
        for content_part in item.get("content", []):
            if content_part.get("type") == "output_text":
                text = content_part.get("text")
                if text:
                    collected.append(text)
    return "\n".join(collected).strip()


def _call_openai(user_prompt: str, batch_label: str) -> str:
    """Synchronous OpenAI call — runs in thread pool to avoid blocking async loop."""
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured")

    logger.info(f"  [{batch_label}] Sending request to OpenAI ({settings.analysis_model})...")
    prompt_chars = len(user_prompt)
    logger.info(f"  [{batch_label}] Prompt size: {prompt_chars:,} chars")
    request_payload = {
        "model": settings.analysis_model,
        "instructions": SYSTEM_PROMPT,
        "input": user_prompt,
        "max_output_tokens": 4096,
    }

    with httpx.Client(
        base_url="https://api.openai.com/v1",
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
        timeout=120.0,
    ) as client:
        response = client.post("/responses", json=request_payload)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError:
            logger.error(
                "  [%s] OpenAI Responses API request failed: %s; body=%s",
                batch_label,
                response.status_code,
                response.text[:1000],
            )
            raise

    payload = response.json()
    usage = payload.get("usage") or {}
    logger.info(
        f"  [{batch_label}] OpenAI responded. "
        f"Input tokens: {usage.get('input_tokens', '?')}, "
        f"output tokens: {usage.get('output_tokens', '?')}"
    )
    return _extract_openai_output_text(payload)


async def _analyze_batch(
    documents: list[Document],
    group: SourceGroup,
    history_section: str,
    user_query: str | None,
    batch_num: int,
    total_batches: int,
    earlier_batch_findings: list[dict] | None = None,
) -> list[dict]:
    """Send one batch of documents to OpenAI, return raw finding dicts."""
    batch_label = f"batch {batch_num}/{total_batches}"
    logger.info(f"  [{batch_label}] Building prompt for {len(documents)} documents...")
    if earlier_batch_findings:
        logger.info(f"  [{batch_label}] Including {len(earlier_batch_findings)} earlier findings to avoid dupes")

    # Build prompt in async context (accesses SQLAlchemy attributes)
    user_prompt = _build_user_prompt(
        documents, group, history_section, user_query,
        batch_num, total_batches, earlier_batch_findings,
    )

    # Run OpenAI call in thread pool to avoid blocking async loop
    loop = asyncio.get_event_loop()
    response_text = await loop.run_in_executor(
        None, partial(_call_openai, user_prompt, batch_label)
    )

    findings = _parse_response(response_text)
    logger.info(f"  [{batch_label}] Parsed {len(findings)} findings from response")
    return findings


async def analyze_source_group(
    source_group_id: uuid.UUID,
    db: AsyncSession,
    user_query: str | None = None,
    ignore_history: bool = False,
    extra_metadata: dict | None = None,
) -> AnalysisRunResult:
    """Analyze all unprocessed documents for a source group.

    Documents are processed in batches. Each batch produces findings.
    All findings share a session_id and analyzed_at timestamp.
    Historical findings are included as context for continuity.
    Documents are marked as analyzed after processing.
    """
    logger.info(f"[ANALYZE] Starting analysis for source group {source_group_id}")
    group = await db.get(SourceGroup, source_group_id)
    if not group:
        raise ValueError(f"Source group {source_group_id} not found")
    logger.info(f"[ANALYZE] Source group: '{group.name}'")

    # Get all unanalyzed documents for this group
    logger.info(f"[ANALYZE] Fetching sources for group...")
    source_ids_result = await db.execute(
        select(Source.id).where(Source.source_group_id == source_group_id)
    )
    source_ids = [row[0] for row in source_ids_result.all()]
    logger.info(f"[ANALYZE] Found {len(source_ids)} sources")

    if not source_ids:
        logger.warning(f"[ANALYZE] No sources in group '{group.name}' — aborting")
        return AnalysisRunResult(findings=[], documents_analyzed=0)

    # Fetch recent documents: last 7 days OR most recent 500, whichever is more
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    logger.info(f"[ANALYZE] Querying recent documents (last 7 days or most recent 500)...")
    docs_result = await db.execute(
        select(Document)
        .where(
            Document.source_id.in_(source_ids),
            Document.analyzed.is_(False),
            Document.published_at >= seven_days_ago,
        )
        .order_by(Document.published_at.desc())
    )
    all_documents = list(docs_result.scalars().all())

    # If fewer than 500 from the time filter, get the most recent 500 instead
    if len(all_documents) < 500:
        docs_result = await db.execute(
            select(Document)
            .where(
                Document.source_id.in_(source_ids),
                Document.analyzed.is_(False),
            )
            .order_by(Document.published_at.desc())
            .limit(500)
        )
        by_count = list(docs_result.scalars().all())
        if len(by_count) > len(all_documents):
            all_documents = by_count

    logger.info(f"[ANALYZE] Found {len(all_documents)} documents to analyze")

    if not all_documents:
        logger.info(f"[ANALYZE] No documents found for this group")
        return AnalysisRunResult(findings=[], documents_analyzed=0)

    # Session metadata
    session_id = str(uuid.uuid4())
    analyzed_at = datetime.now(timezone.utc).isoformat()
    logger.info(f"[ANALYZE] Session ID: {session_id[:8]}...")

    # Fetch historical findings for context
    if ignore_history:
        logger.info("[ANALYZE] Skipping historical findings context for forced reanalysis")
        past_findings = []
        history_section = "No previous findings on record.\n"
    else:
        logger.info(f"[ANALYZE] Fetching historical findings for context...")
        past_findings = await _get_historical_findings(source_group_id, db)
        history_section = _build_history_section(past_findings)
        logger.info(f"[ANALYZE] Loaded {len(past_findings)} historical findings")

    # Split into batches
    batches = [
        all_documents[i : i + BATCH_SIZE]
        for i in range(0, len(all_documents), BATCH_SIZE)
    ]
    total_batches = len(batches)

    logger.info(
        f"[ANALYZE] === STARTING ANALYSIS ==="
        f"\n  Group: {group.name}"
        f"\n  Documents: {len(all_documents)}"
        f"\n  Batches: {total_batches} (batch size: {BATCH_SIZE})"
        f"\n  Historical context: {len(past_findings)} prior findings"
        f"\n  Ignore history: {ignore_history}"
        f"\n  Query: {user_query or '(default — emerging tech)'}"
        f"\n  Model: {settings.analysis_model}"
    )

    # Process each batch and collect findings
    # Earlier batch findings are fed into subsequent batches to prevent duplicates
    all_raw_findings: list[tuple[dict, list[Document]]] = []
    accumulated_findings: list[dict] = []
    for batch_idx, batch_docs in enumerate(batches):
        logger.info(
            f"[ANALYZE] --- Processing batch {batch_idx + 1}/{total_batches} "
            f"({len(batch_docs)} docs) ---"
        )
        raw_findings = await _analyze_batch(
            batch_docs, group, history_section, user_query,
            batch_idx + 1, total_batches,
            earlier_batch_findings=accumulated_findings if accumulated_findings else None,
        )
        for raw in raw_findings:
            all_raw_findings.append((raw, batch_docs))
            accumulated_findings.append(raw)

        logger.info(
            f"[ANALYZE] Batch {batch_idx + 1} complete — "
            f"{len(raw_findings)} new findings"
        )

    logger.info(f"[ANALYZE] All batches complete.")

    if all_raw_findings:
        for document in all_documents:
            document.analyzed = True
    else:
        logger.info(
            "[ANALYZE] The analysis model returned no findings; leaving %s documents unanalyzed for retry",
            len(all_documents),
        )

    # Create Finding objects from all batches
    logger.info(f"[ANALYZE] Creating {len(all_raw_findings)} finding records...")
    created_findings = []
    for i, (raw, batch_docs) in enumerate(all_raw_findings):
        finding = Finding(
            source_group_id=source_group_id,
            title=raw.get("title", "Untitled"),
            summary=raw.get("summary", ""),
            importance=max(1, min(10, raw.get("importance", 5))),
            status="new",
            metadata_={
                "splash_factor": max(1, min(10, raw.get("splash_factor", 5))),
                "legitimacy_score": max(
                    1, min(10, raw.get("legitimacy_score", 5))
                ),
                "session_id": session_id,
                "analyzed_at": analyzed_at,
                "user_query": user_query,
                "documents_analyzed": len(all_documents),
                "batches": total_batches,
                "historical_findings_count": len(past_findings),
                **(extra_metadata or {}),
            },
        )

        # Link to source documents from this batch
        doc_indices = raw.get("document_indices", [])
        for idx in doc_indices:
            if 0 <= idx < len(batch_docs):
                finding.documents.append(batch_docs[idx])

        db.add(finding)
        created_findings.append(finding)
        logger.info(
            f"  Finding {i + 1}: [{finding.importance}/10] {finding.title} "
            f"(splash={raw.get('splash_factor')}, legit={raw.get('legitimacy_score')}, "
            f"{len(doc_indices)} linked docs)"
        )

    await db.flush()
    logger.info(
        f"[ANALYZE] === ANALYSIS COMPLETE ==="
        f"\n  Session: {session_id[:8]}"
        f"\n  Findings created: {len(created_findings)}"
        f"\n  Documents processed: {len(all_documents)}"
        f"\n  Group: {group.name}"
    )
    return AnalysisRunResult(
        findings=created_findings,
        documents_analyzed=len(all_documents),
    )
