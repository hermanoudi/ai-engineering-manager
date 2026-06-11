from unittest.mock import AsyncMock, patch

from app.config import get_settings

VALID_PAYLOAD = {"object_kind": "push", "ref": "refs/heads/main", "commits": []}


def _headers(token: str | None = None, uuid: str = "evt-uuid-1") -> dict:
    headers = {"X-Gitlab-Event-UUID": uuid}
    if token is not None:
        headers["X-Gitlab-Token"] = token
    return headers


async def test_token_valido_enfileira_e_retorna_202(api_client):
    secret = get_settings().gitlab_webhook_secret
    with patch("app.api.v1.webhooks.publish_gitlab_event", AsyncMock()) as publish:
        resp = await api_client.post(
            "/api/v1/webhooks/gitlab", json=VALID_PAYLOAD, headers=_headers(secret)
        )
    assert resp.status_code == 202
    publish.assert_awaited_once()
    assert publish.await_args.args[1] == "evt-uuid-1"


async def test_token_invalido_retorna_401(api_client):
    resp = await api_client.post(
        "/api/v1/webhooks/gitlab", json=VALID_PAYLOAD, headers=_headers("errado")
    )
    assert resp.status_code == 401


async def test_token_ausente_retorna_401(api_client):
    resp = await api_client.post("/api/v1/webhooks/gitlab", json=VALID_PAYLOAD)
    assert resp.status_code == 401


async def test_json_corrompido_retorna_422(api_client):
    secret = get_settings().gitlab_webhook_secret
    resp = await api_client.post(
        "/api/v1/webhooks/gitlab",
        content=b"{nao-eh-json",
        headers={**_headers(secret), "Content-Type": "application/json"},
    )
    assert resp.status_code == 422


async def test_payload_sem_object_kind_retorna_422(api_client):
    secret = get_settings().gitlab_webhook_secret
    resp = await api_client.post(
        "/api/v1/webhooks/gitlab", json={"foo": "bar"}, headers=_headers(secret)
    )
    assert resp.status_code == 422


async def test_fila_indisponivel_retorna_503(api_client):
    secret = get_settings().gitlab_webhook_secret
    with patch(
        "app.api.v1.webhooks.publish_gitlab_event",
        AsyncMock(side_effect=ConnectionError("rabbit down")),
    ):
        resp = await api_client.post(
            "/api/v1/webhooks/gitlab", json=VALID_PAYLOAD, headers=_headers(secret)
        )
    assert resp.status_code == 503
