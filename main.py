from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config.settings import settings
from app.utils.exceptions import AppError
from app.utils.logging import configure_logging, get_logger
from app.utils.responses import error_response

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    logger.info("app_starting", app_name=settings.app_name, env=settings.env)

    import app.tools  # noqa: F401 — register builtin tools
    from app.db.client import close_db, connect_db
    from app.db.indexes import ensure_indexes
    from app.runtime.engine import handle_task_wakeup
    from app.scheduler.apscheduler_backend import (
        set_wakeup_handler,
        start_scheduler,
        stop_scheduler,
    )

    await connect_db()
    await ensure_indexes()
    set_wakeup_handler(handle_task_wakeup)
    start_scheduler()

    logger.info("app_started")
    yield

    stop_scheduler()
    await close_db()
    logger.info("app_stopped")


def create_app() -> FastAPI:
    application = FastAPI(title=settings.app_name, lifespan=lifespan)
    application.include_router(router)

    @application.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        message = "; ".join(
            f"{'.'.join(str(loc) for loc in err.get('loc', []))}: {err.get('msg')}"
            for err in exc.errors()
        )
        return error_response(
            code="VALIDATION_ERROR",
            message=message or "Validation failed",
            status_code=422,
        )

    @application.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_error", error=str(exc))
        return error_response(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred",
            status_code=500,
        )

    return application


app = create_app()
