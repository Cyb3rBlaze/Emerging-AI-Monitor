import logging
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.finding import Finding
from app.models.finding_metric import FindingMetric
from app.services.x_connector import XClient

logger = logging.getLogger(__name__)

# WES weights
W_LIKES = 1.0
W_RETWEETS = 3.0
W_QUOTES = 4.0
W_REPLIES = 0.5
W_BOOKMARKS = 2.0


def compute_wes(metrics: dict) -> float:
    return (
        metrics.get("like_count", 0) * W_LIKES
        + metrics.get("retweet_count", 0) * W_RETWEETS
        + metrics.get("quote_count", 0) * W_QUOTES
        + metrics.get("reply_count", 0) * W_REPLIES
        + metrics.get("bookmark_count", 0) * W_BOOKMARKS
    )


async def collect_finding_metrics(
    finding: Finding, db: AsyncSession
) -> FindingMetric | None:
    """Fetch live metrics for all documents linked to a finding, aggregate, and store."""
    docs = finding.documents
    if not docs:
        logger.info(f"[METRICS] Finding '{finding.title}' has no linked docs, skipping")
        return None

    client = XClient()
    try:
        total_likes = 0
        total_retweets = 0
        total_quotes = 0
        total_replies = 0
        total_bookmarks = 0
        total_impressions = 0
        fetched_count = 0

        for doc in docs:
            tweet_id = (doc.metadata_ or {}).get("tweet_id")
            if not tweet_id and doc.url:
                parts = doc.url.rstrip("/").split("/")
                if len(parts) >= 2 and parts[-2] == "status":
                    tweet_id = parts[-1]
            if not tweet_id:
                continue

            try:
                tweet_data = await client.get_tweet(tweet_id)
                metrics = tweet_data.get("public_metrics", {})
                total_likes += metrics.get("like_count", 0)
                total_retweets += metrics.get("retweet_count", 0)
                total_quotes += metrics.get("quote_count", 0)
                total_replies += metrics.get("reply_count", 0)
                total_bookmarks += metrics.get("bookmark_count", 0)
                total_impressions += metrics.get("impression_count", 0)
                fetched_count += 1
            except Exception as e:
                logger.warning(f"[METRICS] Failed to fetch tweet {tweet_id}: {e}")

        if fetched_count == 0:
            logger.info(f"[METRICS] No tweets fetched for finding '{finding.title}'")
            return None

        breakdown = {
            "total_likes": total_likes,
            "total_retweets": total_retweets,
            "total_quotes": total_quotes,
            "total_replies": total_replies,
            "total_bookmarks": total_bookmarks,
        }

        wes = (
            total_likes * W_LIKES
            + total_retweets * W_RETWEETS
            + total_quotes * W_QUOTES
            + total_replies * W_REPLIES
            + total_bookmarks * W_BOOKMARKS
        )

        metric = FindingMetric(
            finding_id=finding.id,
            timestamp=datetime.now(timezone.utc),
            wes=wes,
            reach=total_impressions,
            breakdown=breakdown,
            doc_count=fetched_count,
        )
        db.add(metric)
        await db.flush()

        logger.info(
            f"[METRICS] '{finding.title}' — WES={wes:.0f}, reach={total_impressions:,}, "
            f"{fetched_count} docs fetched"
        )
        return metric
    finally:
        await client.close()


RECENT_N = 50  # number of recent findings to auto-track


async def rotate_recent_findings(db: AsyncSession) -> int:
    """Mark the top N most recent findings as is_recent, clear the rest."""
    # Clear all current is_recent flags
    old_recent = await db.execute(
        select(Finding).where(Finding.is_recent.is_(True))
    )
    for f in old_recent.scalars().all():
        f.is_recent = False

    # Set is_recent on the top N
    new_recent = await db.execute(
        select(Finding)
        .where(Finding.status != "dismissed")
        .order_by(Finding.created_at.desc())
        .limit(RECENT_N)
    )
    count = 0
    for f in new_recent.scalars().all():
        f.is_recent = True
        count += 1

    await db.flush()
    logger.info(f"[METRICS] Rotated is_recent: {count} findings marked")
    return count


async def collect_metrics_for_tracked_findings(
    db: AsyncSession,
) -> int:
    """Collect metrics for is_recent + manually_watched findings.
    Rotates is_recent first, then collects. No duplicates.
    """
    # Rotate which findings are "recent"
    await rotate_recent_findings(db)

    # Get all tracked findings (is_recent OR manually_watched)
    result = await db.execute(
        select(Finding)
        .options(selectinload(Finding.documents))
        .where(or_(
            Finding.is_recent.is_(True),
            Finding.manually_watched.is_(True),
        ))
    )
    all_findings = list(result.scalars().all())

    watched_count = sum(1 for f in all_findings if f.manually_watched)
    recent_count = sum(
        1 for f in all_findings
        if f.is_recent and not f.manually_watched
    )
    logger.info(
        f"[METRICS] Collecting metrics for {len(all_findings)} findings "
        f"({recent_count} recent, {watched_count} watched)"
    )

    collected = 0
    for finding in all_findings:
        metric = await collect_finding_metrics(finding, db)
        if metric:
            collected += 1

    logger.info(
        f"[METRICS] Done — collected {collected}/{len(all_findings)}"
    )
    return collected
