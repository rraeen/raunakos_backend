from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config.settings import settings
from app.db.repositories.tasks import tasks_repo
from app.utils.logging import get_logger

logger = get_logger(__name__)

_scheduler: AsyncIOScheduler | None = None
_wakeup_handler: Callable[[str], Awaitable[None]] | None = None


def set_wakeup_handler(handler: Callable[[str], Awaitable[None]]) -> None:
    global _wakeup_handler
    _wakeup_handler = handler


def start_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        return
    _scheduler = AsyncIOScheduler(timezone=UTC)
    _scheduler.add_job(
        _poll_due_tasks,
        "interval",
        seconds=settings.scheduler_poll_seconds,
        id="poll_due_tasks",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("scheduler_started", poll_seconds=settings.scheduler_poll_seconds)

    # Fire-and-forget reconciliation on the running event loop
    try:
        import asyncio

        loop = asyncio.get_running_loop()
        loop.create_task(_reconcile_pending_tasks())
    except RuntimeError:
        logger.warning("scheduler_reconcile_deferred", reason="no_running_loop")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("scheduler_stopped")
    _scheduler = None


def schedule_task_wakeup(task_id: str, wake_at: datetime) -> None:
    if _scheduler is None:
        return
    if wake_at.tzinfo is None:
        wake_at = wake_at.replace(tzinfo=UTC)
    else:
        wake_at = wake_at.astimezone(UTC)

    job_id = f"task_{task_id}"
    _scheduler.add_job(
        _wake_task,
        "date",
        run_date=wake_at,
        args=[task_id],
        id=job_id,
        replace_existing=True,
        timezone=UTC,
    )
    logger.info("task_scheduled", task_id=task_id, wake_at=wake_at.isoformat())


async def _wake_task(task_id: str) -> None:
    logger.info("task_wakeup", task_id=task_id)
    claimed = await tasks_repo.claim_due_task(task_id)
    if not claimed:
        logger.info("task_claim_skipped", task_id=task_id, reason="already_claimed_or_missing")
        return

    if _wakeup_handler is not None:
        await _wakeup_handler(task_id)
        return

    logger.warning("task_wakeup_no_handler", task_id=task_id)


async def _poll_due_tasks() -> None:
    due = await tasks_repo.list_due(datetime.now(UTC), limit=20)
    for task in due:
        await _wake_task(task["task_id"])


async def _reconcile_pending_tasks() -> None:
    """Re-register date jobs after restart; wake overdue tasks immediately."""
    now = datetime.now(UTC)
    pending = await tasks_repo.list_pending(limit=500)
    future_count = 0
    overdue_count = 0
    for task in pending:
        task_id = task["task_id"]
        wake_at = task.get("wake_at")
        if wake_at is None:
            continue
        if isinstance(wake_at, str):
            wake_at = datetime.fromisoformat(wake_at)
        if wake_at.tzinfo is None:
            wake_at = wake_at.replace(tzinfo=UTC)
        else:
            wake_at = wake_at.astimezone(UTC)

        if wake_at <= now:
            overdue_count += 1
            await _wake_task(task_id)
        else:
            future_count += 1
            schedule_task_wakeup(task_id, wake_at)

    logger.info(
        "scheduler_reconciled",
        pending=len(pending),
        future=future_count,
        overdue=overdue_count,
    )
