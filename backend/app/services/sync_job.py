from datetime import UTC, datetime

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.logging_setup import get_logger
from app.models import SYNC_RUNS
from app.observability import SYNC_RUNS_TOTAL
from app.redis_client import get_redis
from app.services.aggregates import recompute_collaborators, upsert_cards
from app.services.kanban_parser import parse_rows
from app.services.sheets import read_kanban_rows

log = get_logger(__name__)

SYNC_LOCK_KEY = "kanban:sync:lock"
SYNC_LOCK_TTL_SECONDS = 600


@retry(
    retry=retry_if_exception_type(Exception),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    stop=stop_after_attempt(4),
    reraise=True,
)
async def _read_rows_with_retry() -> list[list[str]]:
    return await read_kanban_rows()


async def run_kanban_sync(db) -> dict:
    """Executa um ciclo de sincronização da planilha do Kanban.

    Retorna um resumo do resultado ({"status": ..., "rows_processed": ...}).
    """
    redis = get_redis()
    acquired = await redis.set(SYNC_LOCK_KEY, "1", nx=True, ex=SYNC_LOCK_TTL_SECONDS)
    if not acquired:
        log.info("kanban_sync_skipped", reason="lock em uso por outra réplica")
        return {"status": "skipped", "rows_processed": 0}

    started_at = datetime.now(UTC)
    try:
        rows = await _read_rows_with_retry()
        cards = parse_rows(rows)
        await upsert_cards(db, cards, started_at)
        await recompute_collaborators(db, cards, started_at)
        await db[SYNC_RUNS].insert_one(
            {
                "status": "success",
                "rows_processed": len(cards),
                "error": "",
                "started_at": started_at,
                "finished_at": datetime.now(UTC),
            }
        )
        SYNC_RUNS_TOTAL.labels(status="success").inc()
        log.info("kanban_sync_success", rows_processed=len(cards))
        return {"status": "success", "rows_processed": len(cards)}
    except Exception as exc:
        await db[SYNC_RUNS].insert_one(
            {
                "status": "failure",
                "rows_processed": 0,
                "error": str(exc),
                "started_at": started_at,
                "finished_at": datetime.now(UTC),
            }
        )
        # Erro crítico: planilha inacessível dispara alerta no Grafana via log estruturado
        SYNC_RUNS_TOTAL.labels(status="failure").inc()
        log.critical("kanban_sync_failed", error=str(exc))
        return {"status": "failure", "rows_processed": 0}
    finally:
        await redis.delete(SYNC_LOCK_KEY)
