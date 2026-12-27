"""Background notification check (runs on startup and then every hour)."""
import asyncio
import logging

from app.core.database import SessionLocal
from app.services.notifications import build_notification_service

logger = logging.getLogger(__name__)


def run_notification_check_once() -> int:
    with SessionLocal() as session:
        created = build_notification_service(session).run_checks()
    logger.info("Notification check finished: %s new notification(s)", created)
    return created


async def notification_loop(interval_seconds: int) -> None:
    while True:
        try:
            await asyncio.to_thread(run_notification_check_once)
        except Exception:  # pragma: no cover - keep the loop alive
            logger.exception("Notification check failed")
        await asyncio.sleep(interval_seconds)
