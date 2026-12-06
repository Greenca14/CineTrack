import asyncio

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.dependencies import get_redis
from app.db.base import Base
from app.db.models.film import Film
from app.db.session import get_db
from app.main import app
from app.routers import films as films_router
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


def test_film_details_maps_series_seasons_and_extra_fields(monkeypatch, client):
    test_client, _ = client

    async def fake_provider_json(path, params):
        if path == "/season":
            assert params["movieId"] == 404900
            return {
                "docs": [{"episodesCount": 7}, {"episodesCount": 13}],
                "total": 2,
            }
        return {
            "id": 404900,
            "name": "Во все тяжкие",
            "alternativeName": "Breaking Bad",
            "year": 2008,
            "type": "tv-series",
            "isSeries": True,
            "movieLength": None,
            "seriesLength": 47,
            "releaseYears": [{"start": 2008, "end": 2013}],
            "genres": [{"name": "драма"}],
            "countries": [{"name": "США"}],
            "ageRating": 18,
            "votes": {"kp": 920087},
            "externalId": {"imdb": "tt0903747"},
            "slogan": "Say my name",
            "rating": {"kp": 8.9, "imdb": 9.5},
            "description": "История учителя химии.",
            "premiere": {"world": "2008-01-20T00:00:00.000Z"},
            "budget": {"value": 3000000, "currency": "$"},
            "fees": {"world": {"value": 4000000, "currency": "$"}},
            "persons": [
                {"name": "Винс Гиллиган", "enProfession": "director"},
                {"name": "Брайан Крэнстон", "enProfession": "actor"},
            ],
            "awards": [{"name": "Эмми"}],
            "top250": 42,
        }

    monkeypatch.setattr(
        poiskkino_service, "_provider_get_json", fake_provider_json
    )
    response = test_client.get("/films/404900")

    assert response.status_code == 200
    body = response.json()
    assert body["is_series"] is True
    assert body["year"] == 2008
    assert body["year_end"] == 2013
    assert body["episode_runtime"] == 47
    assert body["seasons_count"] == 2
    assert body["episodes"] == 20
    assert body["countries"] == ["США"]
    assert body["age_rating"] == 18
    assert body["votes_kp"] == 920087
    assert body["imdb_id"] == "tt0903747"
    assert body["budget"] == "3 000 000 $"
    assert body["fees_world"] == "4 000 000 $"
    assert body["top250"] == 42
    assert body["awards_count"] == 1
    assert body["directors"] == ["Винс Гиллиган"]
    assert body["actors"] == ["Брайан Крэнстон"]


def test_film_details_falls_back_to_stored_film(monkeypatch, client):
    test_client, _ = client

    async def failing_provider_json(path, params):
        raise poiskkino_service.PoiskKinoError("provider down")

    stored_film = Film(
        kinopoisk_id=777001,
        title="Stored Film",
        year=2001,
        runtime=100,
        genres=["драма"],
    )

    async def fake_get_film(_db, _kinopoisk_id):
        return stored_film

    monkeypatch.setattr(
        poiskkino_service, "_provider_get_json", failing_provider_json
    )
    monkeypatch.setattr(films_router, "get_film_by_kinopoisk_id", fake_get_film)

    response = test_client.get("/films/777001")

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Stored Film"
    assert body["year"] == 2001
    assert body["is_series"] is False


def test_film_details_ignores_total_series_length_as_episode_count(
    monkeypatch, client
):
    """`totalSeriesLength` is total minutes, not an episode count."""
    test_client, _ = client

    async def fake_provider_json(path, params):
        if path == "/season":
            return {
                "docs": [
                    {"episodesCount": count}
                    for count in (21, 13, 13, 13, 13, 13)
                ],
                "total": 6,
            }
        return {
            "id": 79848,
            "name": "Сопрано",
            "alternativeName": "The Sopranos",
            "year": 1999,
            "type": "tv-series",
            "isSeries": True,
            "seriesLength": 55,
            "totalSeriesLength": 5160,
            "releaseYears": [{"start": 1999, "end": 2007}],
            "rating": {"kp": 9.1},
        }

    monkeypatch.setattr(
        poiskkino_service, "_provider_get_json", fake_provider_json
    )
    body = test_client.get("/films/79848").json()

    assert body["is_series"] is True
    assert body["seasons_count"] == 6
    assert body["episodes"] == 86
    assert body["episode_runtime"] == 55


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
