from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.config import get_settings
from app.core.security import get_current_user_email, hash_password
from app.models import USERS
from app.services.seed import seed_admin_user


async def _create_user(db, email="em@example.com", password="secret123"):
    await db[USERS].insert_one(
        {"email": email, "name": "EM", "password_hash": hash_password(password)}
    )


async def test_login_valido(api_client, db):
    await _create_user(db)
    resp = await api_client.post(
        "/api/v1/auth/login", json={"email": "em@example.com", "password": "secret123"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["email"] == "em@example.com"


async def test_login_senha_errada(api_client, db):
    await _create_user(db)
    resp = await api_client.post(
        "/api/v1/auth/login", json={"email": "em@example.com", "password": "errada"}
    )
    assert resp.status_code == 401


async def test_login_usuario_inexistente(api_client, db):
    resp = await api_client.post(
        "/api/v1/auth/login", json={"email": "naoexiste@example.com", "password": "x"}
    )
    assert resp.status_code == 401


async def test_token_expirado_rejeitado():
    settings = get_settings()
    expired = jwt.encode(
        {"sub": "em@example.com", "exp": datetime.now(UTC) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=expired)
    with pytest.raises(HTTPException) as exc:
        await get_current_user_email(credentials)
    assert exc.value.status_code == 401


async def test_requisicao_sem_token_rejeitada():
    with pytest.raises(HTTPException) as exc:
        await get_current_user_email(None)
    assert exc.value.status_code == 401


async def test_seed_cria_admin_quando_vazio(db):
    created = await seed_admin_user(db)
    assert created is True
    user = await db[USERS].find_one({})
    assert user is not None
    assert user["password_hash"] != get_settings().admin_password


async def test_seed_nao_duplica(db):
    await _create_user(db)
    created = await seed_admin_user(db)
    assert created is False
    assert await db[USERS].count_documents({}) == 1
