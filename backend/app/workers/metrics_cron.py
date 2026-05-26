import asyncio
import logging

from app.database import async_session
from app.services.metrics_service import collect_metrics_for_tracked_findings

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 3600  # 1 hour


async def metrics_cron_loop():
    """Background loop that collects finding metrics every hour."""
    logger.info("[CRON] Metrics collection cron started (interval: 1 hour)")
    while True:
        await asyncio.sleep(INTERVAL_SECONDS)
        logger.info("[CRON] Running scheduled metrics collection...")
        try:
            async with async_session() as session:
                try:
                    count = await collect_metrics_for_tracked_findings(
                        session
                    )
                    await session.commit()
                    logger.info(f"[CRON] Metrics collection complete — {count} findings updated")
                except Exception:
                    await session.rollback()
                    logger.exception("[CRON] Metrics collection failed")
        except Exception:
            logger.exception("[CRON] Session error during metrics collection")
