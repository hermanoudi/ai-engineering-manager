import httpx
import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db import set_db_for_tests
from app.main import create_app
from app.models import ensure_indexes


@pytest.fixture
async def db():
    client = AsyncMongoMockClient()
    database = client["test_db"]
    await ensure_indexes(database)
    set_db_for_tests(database)
    yield database
    set_db_for_tests(None)


@pytest.fixture
async def api_client(db):
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
