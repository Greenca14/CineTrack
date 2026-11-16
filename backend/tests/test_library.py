import asyncio
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.dependencies import get_db
from app.core.security import create_token
from app.db.base import Base
from app.db.models.user import User
from app.main import app


@pytest.fixture
def authenticated_client(tmp_path):
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'library-test.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as session:
            user = User(
                email="library@example.com",
                username="library_user",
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
    token = create_token(user_id, "access", timedelta(minutes=5))
    with TestClient(app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_watchlist_and_library_status_flow(authenticated_client):
    film = {
        "kinopoisk_id": 603,
        "title": "The Matrix",
        "year": 1999,
        "genres": ["Action", "Sci-Fi"],
    }
    created = authenticated_client.post("/watchlist", json={"film": film})
    assert created.status_code == 201
    item = created.json()
    assert item["status"] == "planned"

    watchlist = authenticated_client.get("/watchlist")
    assert watchlist.status_code == 200
    assert watchlist.json()["total"] == 1

    duplicate = authenticated_client.post("/watchlist", json={"film": film})
    assert duplicate.status_code == 409

    updated = authenticated_client.patch(
        f"/library/{item['id']}",
        json={"status": "watching", "is_favorite": True},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "watching"
    assert updated.json()["is_favorite"] is True

    assert authenticated_client.get("/watchlist").json()["total"] == 0
    library = authenticated_client.get(
        "/library", params={"status": "watching", "is_favorite": True}
    )
    assert library.status_code == 200
    assert library.json()["total"] == 1

    deleted = authenticated_client.delete(f"/library/{item['id']}")
    assert deleted.status_code == 204
    assert authenticated_client.get("/library").json()["total"] == 0