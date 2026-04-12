from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def mock_db():
    """Mock asyncpg pool."""
    pool = AsyncMock()
    pool.fetch = AsyncMock(return_value=[])
    pool.fetchrow = AsyncMock(return_value=None)
    pool.fetchval = AsyncMock(return_value=0)
    pool.execute = AsyncMock()
    pool.acquire = AsyncMock()
    return pool


@pytest.fixture
def mock_redis():
    """Mock async Redis client."""
    client = AsyncMock()
    client.get = AsyncMock(return_value=None)
    client.set = AsyncMock()
    client.delete = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    return client


@pytest.fixture
def mock_meili():
    """Mock Meilisearch client."""
    client = MagicMock()
    index = MagicMock()
    index.search = MagicMock(
        return_value={
            "hits": [],
            "estimatedTotalHits": 0,
            "facetDistribution": {},
        }
    )
    client.index = MagicMock(return_value=index)
    return client


@pytest.fixture
def app(mock_db, mock_redis, mock_meili):
    """Create a FastAPI test app with mocked dependencies."""
    from main import app as _app

    _app.state.db = mock_db
    _app.state.redis = mock_redis
    _app.state.meili = mock_meili
    return _app


@pytest.fixture
def client(app):
    """Create a TestClient for the FastAPI app."""
    return TestClient(app, raise_server_exceptions=False)
