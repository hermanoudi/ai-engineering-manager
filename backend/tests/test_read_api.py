from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import create_access_token
from app.models import COLLABORATORS, GITLAB_EVENTS, KANBAN_CARDS, SYNC_RUNS


@pytest.fixture
def auth_headers():
    return {"Authorization": f"Bearer {create_access_token('em@example.com')}"}


async def _seed_data(db):
    now = datetime.now(UTC)
    await db[COLLABORATORS].insert_one(
        {
            "email": "ana@corp.com",
            "name": "Ana",
            "squad": "iqueijo",
            "kanban": {
                "active_cards": 1,
                "blocked_cards": 0,
                "done_this_week": 1,
                "avg_execution_time": 2.0,
                "total_cards": 2,
            },
            "gitlab": {"commits": 5, "mrs_opened": 2, "mrs_merged": 1, "approvals": 3},
        }
    )
    await db[KANBAN_CARDS].insert_many(
        [
            {
                "cod_card": "CARD-1",
                "type": "feature",
                "created_at": now - timedelta(days=5),
                "owner": "Ana",
                "email": "ana@corp.com",
                "deadline": None,
                "finished": True,
                "done_date": now - timedelta(days=1),
                "execution_time": 2.0,
            },
            {
                "cod_card": "CARD-2",
                "type": "bug",
                "created_at": now - timedelta(days=3),
                "owner": "Ana",
                "email": "ana@corp.com",
                "deadline": None,
                "finished": False,
                "done_date": None,
                "execution_time": 0.0,
            },
        ]
    )
    await db[SYNC_RUNS].insert_one(
        {
            "status": "success",
            "rows_processed": 2,
            "error": "",
            "started_at": now - timedelta(hours=1),
            "finished_at": now - timedelta(hours=1),
        }
    )
    await db[GITLAB_EVENTS].insert_one(
        {
            "event_uuid": "commit:abc",
            "event_type": "push",
            "author_email": "ana@corp.com",
            "branch": "main",
            "payload_summary": {},
            "received_at": now,
        }
    )


async def test_rotas_exigem_token(api_client, db):
    for path in [
        "/api/v1/squad/metrics",
        "/api/v1/collaborators",
        "/api/v1/collaborators/x@y.com",
        "/api/v1/flow/metrics",
        "/api/v1/ingestion/status",
    ]:
        resp = await api_client.get(path)
        assert resp.status_code == 401, path


async def test_squad_metrics(api_client, db, auth_headers):
    await _seed_data(db)
    resp = await api_client.get("/api/v1/squad/metrics", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["kanban"]["total_cards"] == 2
    assert body["gitlab"]["commits"] == 5
    assert body["last_sync_at"] is not None


async def test_lista_colaboradores(api_client, db, auth_headers):
    await _seed_data(db)
    resp = await api_client.get("/api/v1/collaborators", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["email"] == "ana@corp.com"


async def test_perfil_colaborador(api_client, db, auth_headers):
    await _seed_data(db)
    resp = await api_client.get("/api/v1/collaborators/ana@corp.com", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["gitlab"]["approvals"] == 3
    assert len(body["cards"]) == 2


async def test_perfil_inexistente_404(api_client, db, auth_headers):
    resp = await api_client.get("/api/v1/collaborators/nao@existe.com", headers=auth_headers)
    assert resp.status_code == 404


async def test_flow_metrics_com_filtro(api_client, db, auth_headers):
    await _seed_data(db)
    resp = await api_client.get("/api/v1/flow/metrics", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["finished_cards"] == 1
    assert body["avg_lead_time_days"] == 4
    assert body["avg_cycle_time"] == 2.0

    start = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    resp = await api_client.get(
        "/api/v1/flow/metrics", params={"start": start}, headers=auth_headers
    )
    assert resp.json()["finished_cards"] == 0


async def test_ingestion_status(api_client, db, auth_headers):
    await _seed_data(db)
    resp = await api_client.get("/api/v1/ingestion/status", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["sync_runs"]) == 1
    assert body["last_webhook_event_at"] is not None
    assert body["last_sync_at"] is not None
