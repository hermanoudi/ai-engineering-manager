from unittest.mock import AsyncMock, patch

import pytest
from fakeredis import aioredis as fakeaioredis

from app.models import COLLABORATORS, KANBAN_CARDS, SYNC_RUNS
from app.redis_client import set_redis_for_tests
from app.services.kanban_parser import EXPECTED_COLUMNS
from app.services.sync_job import SYNC_LOCK_KEY, run_kanban_sync

ROWS = [
    list(EXPECTED_COLUMNS),
    ["CARD-1", "feature", "01/06/2026", "Ana", "ana@corp.com", "", "TRUE", "08/06/2026", "2.0"],
    ["CARD-2", "bug", "02/06/2026", "Ana", "ana@corp.com", "", "FALSE", "", "1.0"],
    ["CARD-3", "feature", "03/06/2026", "", "", "", "FALSE", "", "abc"],
]


@pytest.fixture
def fake_redis():
    client = fakeaioredis.FakeRedis(decode_responses=True)
    set_redis_for_tests(client)
    yield client
    set_redis_for_tests(None)


async def test_sync_sucesso(db, fake_redis):
    with patch("app.services.sync_job.read_kanban_rows", AsyncMock(return_value=ROWS)):
        result = await run_kanban_sync(db)

    assert result["status"] == "success"
    assert result["rows_processed"] == 3

    assert await db[KANBAN_CARDS].count_documents({}) == 3
    ana = await db[COLLABORATORS].find_one({"email": "ana@corp.com"})
    assert ana["kanban"]["total_cards"] == 2
    assert ana["kanban"]["active_cards"] == 1

    run = await db[SYNC_RUNS].find_one({})
    assert run["status"] == "success"
    assert run["rows_processed"] == 3


async def test_sync_pula_quando_lock_ativo(db, fake_redis):
    await fake_redis.set(SYNC_LOCK_KEY, "1")
    result = await run_kanban_sync(db)
    assert result["status"] == "skipped"
    assert await db[SYNC_RUNS].count_documents({}) == 0


async def test_sync_falha_registra_sync_run(db, fake_redis):
    with patch(
        "app.services.sync_job._read_rows_with_retry",
        AsyncMock(side_effect=RuntimeError("planilha inacessível")),
    ):
        result = await run_kanban_sync(db)

    assert result["status"] == "failure"
    run = await db[SYNC_RUNS].find_one({})
    assert run["status"] == "failure"
    assert "planilha" in run["error"]
    # lock liberado mesmo em falha
    assert await fake_redis.get(SYNC_LOCK_KEY) is None


async def test_sync_upsert_idempotente(db, fake_redis):
    with patch("app.services.sync_job.read_kanban_rows", AsyncMock(return_value=ROWS)):
        await run_kanban_sync(db)
        await run_kanban_sync(db)

    assert await db[KANBAN_CARDS].count_documents({}) == 3
    assert await db[COLLABORATORS].count_documents({}) == 1
