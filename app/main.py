"""Application entry point (composition root)."""
import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import AppError
from app.seed import seed_database
from app.services.notification_scheduler import notification_loop

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
config = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as session:
        seed_database(session, demo=config.seed_demo_data)
    task = None
    if config.enable_scheduler:
        task = asyncio.create_task(notification_loop(config.notification_check_interval_seconds))
    yield
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title=config.app_name,
    version="1.0.0",
    description="REST API системи управління автопарком (курсовий проєкт).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=False,  # JWT передається в заголовку Authorization, cookies не потрібні
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    parts = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err.get("loc", []) if p not in ("body", "query", "path"))
        parts.append(f"{loc}: {err.get('msg')}" if loc else str(err.get("msg")))
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Некоректні дані: " + "; ".join(parts),
            "errors": [{k: e.get(k) for k in ("loc", "msg", "type")} for e in exc.errors()],
        },
    )


app.include_router(api_router, prefix=config.api_prefix)


@app.get("/", include_in_schema=False)
def root():
    return {"name": config.app_name, "docs": "/docs", "api": config.api_prefix}
