import asyncio
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.dependencies import get_db
from app.core.security import create_token
from app.db.base import Base
from app.db.models.entry import Entry
from app.db.models.film import Film
from app.db.models.user import User
from app.main import app


@pytest.fixture
def social_client(tmp_path):
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'social-test.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as session:
            viewer = User(
                email="viewer@example.com",
                username="viewer",
                password_hash="unused",
            )
            followed = User(
                email="followed@example.com",
                username="followed",
                password_hash="unused",
            )
            other = User(
                email="other@example.com",
                username="other",
                password_hash="unused",
            )
            film = Film(kinopoisk_id=1, title="Film", genres=["Drama"])
            session.add_all([viewer, followed, other, film])
            await session.flush()
            session.add_all(
                [
                    Entry(
                        user_id=str(followed.id),
                        film_id=film.id,
                        watched_at=date(2025, 5, 1),
                        review="from followed user",
                    ),
                    Entry(
                        user_id=str(other.id),
                        film_id=film.id,
                        watched_at=date(2025, 5, 2),
                        review="from unrelated user",
                    ),
                ]
            )
            await session.commit()
            return str(viewer.id)

    viewer_id = asyncio.run(setup_database())

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    token = create_token(viewer_id, "access", timedelta(minutes=5))
    with TestClient(app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_follow_and_feed_lifecycle(social_client):
    assert social_client.get("/users/followed/follow").json() == {
        "username": "followed",
        "is_following": False,
    }

    followed = social_client.post("/users/followed/follow")
    assert followed.status_code == 201
    assert followed.json()["username"] == "followed"
    assert social_client.get("/users/followed/follow").json() == {
        "username": "followed",
        "is_following": True,
    }

    duplicate = social_client.post("/users/followed/follow")
    assert duplicate.status_code == 409
    assert social_client.post("/users/viewer/follow").status_code == 400
    assert social_client.post("/users/missing/follow").status_code == 404
    assert social_client.get("/users/missing/follow").status_code == 404

    feed = social_client.get("/feed", params={"limit": 1})
    assert feed.status_code == 200
    assert len(feed.json()["results"]) == 1
    assert feed.json()["results"][0]["username"] == "followed"
    assert feed.json()["results"][0]["entry"]["review"] == "from followed user"

    unfollowed = social_client.delete("/users/followed/follow")
    assert unfollowed.status_code == 204
    assert social_client.get("/users/followed/follow").json() == {
        "username": "followed",
        "is_following": False,
    }
    assert social_client.get("/feed").json()["results"] == []