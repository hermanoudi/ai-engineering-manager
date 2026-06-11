from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.config import get_settings
from app.db import close_mongo, connect_mongo, get_db
from app.logging_setup import configure_logging, get_logger
from app.models import ensure_indexes
from app.observability import instrument_fastapi, metrics_app, setup_tracing
from app.redis_client import close_redis
from app.services.seed import seed_admin_user
from app.services.sync_job import run_kanban_sync

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = get_settings()
    db = await connect_mongo()
    await ensure_indexes(db)
    await seed_admin_user(db)

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        lambda: run_kanban_sync(get_db()),
        "interval",
        minutes=settings.sync_interval_minutes,
        id="kanban_sync",
    )
    scheduler.start()
    log.info("startup", db=db.name, sync_interval_minutes=settings.sync_interval_minutes)
    yield
    scheduler.shutdown(wait=False)
    await close_redis()
    await close_mongo()
    log.info("shutdown")


def create_app() -> FastAPI:
    app = FastAPI(title="AI Engineering Manager Assistant", lifespan=lifespan)
    app.include_router(api_router)
    app.mount("/metrics", metrics_app)
    setup_tracing("ai-em-assistant-api")
    instrument_fastapi(app)
    return app


app = create_app()
