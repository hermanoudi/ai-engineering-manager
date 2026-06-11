import pytest
from fakeredis import aioredis as fakeaioredis

from app.models import COLLABORATORS, GITLAB_EVENTS
from app.redis_client import set_redis_for_tests
from app.workers.processor import process_gitlab_event
from tests.test_gitlab_parsers import MR_OPEN_PAYLOAD, NOTE_PAYLOAD, PUSH_PAYLOAD


@pytest.fixture
def fake_redis():
    client = fakeaioredis.FakeRedis(decode_responses=True)
    set_redis_for_tests(client)
    yield client
    set_redis_for_tests(None)


async def test_push_incrementa_commits(db, fake_redis):
    result = await process_gitlab_event(db, fake_redis, PUSH_PAYLOAD, "uuid-1")
    assert result["applied"] == 2

    ana = await db[COLLABORATORS].find_one({"email": "ana@corp.com"})
    assert ana["gitlab"]["commits"] == 1
    assert await db[GITLAB_EVENTS].count_documents({}) == 2


async def test_webhook_reenviado_descartado(db, fake_redis):
    await process_gitlab_event(db, fake_redis, PUSH_PAYLOAD, "uuid-1")
    result = await process_gitlab_event(db, fake_redis, PUSH_PAYLOAD, "uuid-1")

    assert result["applied"] == 0
    assert result["discarded_duplicate"] == 2
    ana = await db[COLLABORATORS].find_one({"email": "ana@corp.com"})
    assert ana["gitlab"]["commits"] == 1


async def test_branch_nao_monitorada_descartada(db, fake_redis):
    payload = {**PUSH_PAYLOAD, "ref": "refs/heads/feature/legacy-test"}
    result = await process_gitlab_event(db, fake_redis, payload, "uuid-2")

    assert result["applied"] == 0
    assert result["discarded_branch"] == 2
    assert await db[GITLAB_EVENTS].count_documents({}) == 0


async def test_mr_e_note_incrementam_contadores(db, fake_redis):
    await process_gitlab_event(db, fake_redis, MR_OPEN_PAYLOAD, "uuid-3")
    await process_gitlab_event(db, fake_redis, NOTE_PAYLOAD, "uuid-4")

    ana = await db[COLLABORATORS].find_one({"email": "ana@corp.com"})
    bob = await db[COLLABORATORS].find_one({"email": "bob@corp.com"})
    assert ana["gitlab"]["mrs_opened"] == 1
    assert bob["gitlab"]["approvals"] == 1


async def test_duplicata_apos_ttl_bloqueada_pelo_mongo(db, fake_redis):
    """Simula TTL expirado limpando o Redis entre os dois processamentos."""
    await process_gitlab_event(db, fake_redis, PUSH_PAYLOAD, "uuid-5")
    await fake_redis.flushall()
    result = await process_gitlab_event(db, fake_redis, PUSH_PAYLOAD, "uuid-5")

    # Redis deixou passar, mas o índice único do Mongo segurou a duplicata
    assert result["applied"] == 2
    ana = await db[COLLABORATORS].find_one({"email": "ana@corp.com"})
    assert ana["gitlab"]["commits"] == 1
    assert await db[GITLAB_EVENTS].count_documents({}) == 2
