import asyncio
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.dependencies import get_db, get_redis
from app.core.security import create_token
from app.db.base import Base
from app.db.models.user import User
from app.main import app


class FakeRedis:
    def __init__(self):
        self.values = {}

    async def exists(self, key):
        return int(key in self.values)

    async def set(self, key, value, ex, nx=False):
        if nx and key in self.values:
            return None
        self.values[key] = (value, ex)
        return True


@pytest.fixture
def auth_client(tmp_path):
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'auth-logout-test.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    redis = FakeRedis()

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as session:
            user = User(
                email="logout@example.com",
                username="logout_user",
                password_hash="unused",
            )
            session.add(user)
            await session.commit()
            return str(user.id)

    user_id = asyncio.run(setup_database())

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = lambda: redis
    with TestClient(app, base_url="https://testserver") as client:
        yield client, redis, user_id
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def set_refresh_cookie(client, token):
    client.cookies.set("refresh_token", token, path="/api/auth")


def test_refresh_rotates_and_revokes_old_token(auth_client):
    client, redis, user_id = auth_client
    old_token = create_token(user_id, "refresh", timedelta(hours=1))
    set_refresh_cookie(client, old_token)

    refreshed = client.post("/auth/refresh")
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]
    new_token = refreshed.cookies.get("refresh_token")
    assert new_token and new_token != old_token

    replay = client.post("/auth/refresh", cookies={"refresh_token": old_token})
    assert replay.status_code == 401
    assert redis.values


def test_logout_revokes_refresh_token_and_clears_cookie(auth_client):
    client, redis, user_id = auth_client
    refresh_token = create_token(user_id, "refresh", timedelta(hours=1))
    set_refresh_cookie(client, refresh_token)

    logout = client.post("/auth/logout")
    assert logout.status_code == 204
    assert "refresh_token=" in logout.headers["set-cookie"]
    assert "Max-Age=0" in logout.headers["set-cookie"]
    assert redis.values
    assert client.post("/auth/refresh").status_code == 401


def test_logout_clears_cookie_when_redis_is_unavailable(auth_client, monkeypatch):
    client, redis, user_id = auth_client
    refresh_token = create_token(user_id, "refresh", timedelta(hours=1))
    set_refresh_cookie(client, refresh_token)

    async def fail_to_revoke(*args, **kwargs):
        raise RedisError("Redis unavailable")

    monkeypatch.setattr(redis, "set", fail_to_revoke)
    logout = client.post("/auth/logout")

    assert logout.status_code == 204
    assert "Max-Age=0" in logout.headers["set-cookie"]