import asyncio
from datetime import date, timedelta
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.dependencies import get_db, get_redis
from app.core.security import create_token
from app.db.base import Base
from app.db.models.entry import Entry
from app.db.models.film import Film
from app.db.models.user import User
from app.main import app
from app.services import year_card_service


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.expirations = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, ex):
        self.values[key] = value
        self.expirations[key] = ex


@pytest.fixture
def year_card_client(tmp_path):
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'year-card-test.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as session:
            user = User(
                email="card@example.com",
                username="card_user",
                password_hash="unused",
            )
            film = Film(
                kinopoisk_id=603,
                title="The Matrix",
                year=1999,
                genres=["Sci-Fi", "Action"],
                runtime=136,
            )
            session.add_all([user, film])
            await session.flush()
            session.add(
                Entry(
                    user_id=str(user.id),
                    film_id=film.id,
                    rating=9,
                    watched_at=date(2025, 6, 15),
                )
            )
            await session.commit()
            return str(user.id)

    user_id = asyncio.run(setup_database())

    async def override_get_db():
        async with session_factory() as session:
            yield session

    fake_redis = FakeRedis()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = lambda: fake_redis
    token = create_token(user_id, "access", timedelta(minutes=5))
    with TestClient(app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client, fake_redis
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_year_card_returns_png_and_uses_redis_cache(monkeypatch, year_card_client):
    client, fake_redis = year_card_client
    first = client.get("/me/year-card", params={"year": 2025})

    assert first.status_code == 200
    assert first.headers["content-type"] == "image/png"
    with Image.open(BytesIO(first.content)) as image:
        assert image.size == (1200, 630)

    assert next(iter(fake_redis.expirations.values())) == 86400

    async def fail_if_regenerated(db, user_id, year):
        raise AssertionError("Expected the cached PNG")

    monkeypatch.setattr(year_card_service, "_build_summary", fail_if_regenerated)
    second = client.get("/me/year-card", params={"year": 2025})
    assert second.status_code == 200
    assert second.content == first.content