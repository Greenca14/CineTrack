import asyncio

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.dependencies import get_redis
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services import poiskkino_service


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.expirations = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, ex):
        self.values[key] = value
        self.expirations[key] = ex


@pytest.fixture(autouse=True)
def clear_provider_memory_cache():
    """Keep the in-process catalog/search cache from leaking between tests."""
    poiskkino_service.clear_memory_cache()
    yield
    poiskkino_service.clear_memory_cache()


@pytest.fixture
def client(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'films-test.db'}")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    asyncio.run(setup_database())

    async def override_get_db():
        async with session_factory() as session:
            yield session

    fake_redis = FakeRedis()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = lambda: fake_redis
    with TestClient(app) as test_client:
        yield test_client, fake_redis
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_search_maps_provider_results_and_caches(monkeypatch, client):
    test_client, fake_redis = client
    provider_calls = []

    async def fake_provider_search(query, page):
        provider_calls.append((query, page))
        return {
            "docs": [
                {
                    "id": 603,
                    "name": "The Matrix",
                    "alternativeName": "The Matrix",
                    "year": 1999,
                    "poster": {"url": "https://example.test/matrix.jpg"},
                    "genres": [{"name": "Action"}, {"name": "Sci-Fi"}],
                    "movieLength": 136,
                    "rating": {"kp": 8.5, "imdb": 8.7},
                }
            ],
            "pages": 4,
        }

    monkeypatch.setattr(poiskkino_service, "_fetch_provider_search", fake_provider_search)
    first = test_client.get("/films/search", params={"q": "  Matrix  ", "page": 2})
    second = test_client.get("/films/search", params={"q": "matrix", "page": 2})

    assert first.status_code == 200
    assert first.json()["source"] == "poiskkino"
    assert first.json()["results"][0]["kinopoisk_id"] == 603
    assert first.json()["results"][0]["genres"] == ["Action", "Sci-Fi"]
    assert first.json()["total_pages"] == 4
    assert second.json()["source"] == "cache"
    assert provider_calls == [("Matrix", 2)]
    assert next(iter(fake_redis.expirations.values())) == 86400


def test_search_rejects_blank_query(client):
    test_client, _ = client
    response = test_client.get("/films/search", params={"q": "   "})
    assert response.status_code == 422


def test_catalog_returns_eight_movies_and_caches(monkeypatch, client):
    test_client, fake_redis = client
    provider_calls = []

    async def fake_provider_catalog(page):
        provider_calls.append(page)
        return {
            "docs": [
                {
                    "id": movie_id,
                    "name": f"Film {movie_id}",
                    "rating": {"kp": 9.0 - movie_id / 10},
                }
                for movie_id in range(1, 9)
            ],
            "pages": 25,
        }

    monkeypatch.setattr(
        poiskkino_service, "_fetch_provider_catalog", fake_provider_catalog
    )
    first = test_client.get("/films/catalog", params={"page": 1})
    second = test_client.get("/films/catalog", params={"page": 1})

    assert first.status_code == 200
    assert len(first.json()["results"]) == 8
    # The demo plan only serves the first pages, so deeper pages are clamped.
    assert first.json()["total_pages"] == settings.POISKKINO_MAX_PAGE
    assert first.json()["source"] == "poiskkino"
    assert second.json()["source"] == "cache"
    assert provider_calls == [1]
    assert next(iter(fake_redis.expirations.values())) == 86400


def test_catalog_cors_allows_vite_fallback_port(client):
    test_client, _ = client

    response = test_client.options(
        "/films/catalog",
        headers={
            "Origin": "http://localhost:5174",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5174"


def test_catalog_loads_when_redis_is_unavailable(monkeypatch, client):
    test_client, _ = client

    class UnavailableRedis:
        async def get(self, key):
            raise RedisError("Redis unavailable")

        async def set(self, key, value, ex):
            raise RedisError("Redis unavailable")

    async def fake_provider_catalog(page):
        return {
            "docs": [{"id": 1, "name": "Film 1", "rating": {"kp": 9.0}}],
            "pages": 1,
        }

    app.dependency_overrides[get_redis] = lambda: UnavailableRedis()
    monkeypatch.setattr(
        poiskkino_service, "_fetch_provider_catalog", fake_provider_catalog
    )
    response = test_client.get("/films/catalog")

    assert response.status_code == 200
    assert response.json()["source"] == "poiskkino"
    assert response.json()["results"][0]["title"] == "Film 1"
