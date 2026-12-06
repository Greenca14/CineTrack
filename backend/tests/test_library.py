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


def test_library_status_filter_and_server_side_sort(authenticated_client):
    films = [
        ("Zebra", 701, "watching"),
        ("Alpha", 702, "planned"),
        ("Middle", 703, "on_hold"),
    ]

    for title, kinopoisk_id, status in films:
        response = authenticated_client.post(
            "/library",
            json={
                "film": {
                    "kinopoisk_id": kinopoisk_id,
                    "title": title,
                    "year": 2020,
                    "genres": ["Drama"],
                },
                "status": "planned",
            },
        )
        assert response.status_code == 201
        if status != "planned":
            updated = authenticated_client.patch(
                f"/library/{response.json()['id']}",
                json={"status": status},
            )
            assert updated.status_code == 200

    filtered = authenticated_client.get(
        "/library", params={"status": "watching", "limit": 1}
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["results"][0]["film"]["title"] == "Zebra"

    by_title = authenticated_client.get("/library", params={"sort_by": "title"})
    assert [item["film"]["title"] for item in by_title.json()["results"]] == [
        "Alpha",
        "Middle",
        "Zebra",
    ]

    by_status = authenticated_client.get("/library", params={"sort_by": "status"})
    assert [item["status"] for item in by_status.json()["results"]] == [
        "planned",
        "watching",
        "on_hold",
    ]


def test_marking_library_item_watched_creates_diary_and_restores_status(
    authenticated_client,
):
    film = {
        "kinopoisk_id": 603,
        "title": "The Matrix",
        "year": 1999,
        "genres": ["Action", "Sci-Fi"],
    }
    created = authenticated_client.post("/watchlist", json={"film": film})
    assert created.status_code == 201
    item = created.json()

    missing_date = authenticated_client.patch(
        f"/library/{item['id']}", json={"status": "watched"}
    )
    assert missing_date.status_code == 422

    favorite = authenticated_client.patch(
        f"/library/{item['id']}", json={"is_favorite": True}
    )
    assert favorite.status_code == 200

    watched = authenticated_client.patch(
        f"/library/{item['id']}",
        json={
            "status": "watched",
            "watched_at": "2026-10-20",
            "rating": 9,
            "review": "Still a classic",
        },
    )
    assert watched.status_code == 200
    assert watched.json()["status"] == "watched"
    assert watched.json()["is_favorite"] is True

    diary = authenticated_client.get("/entries")
    assert diary.status_code == 200
    assert diary.json()["total"] == 1
    entry = diary.json()["results"][0]
    assert entry["watched_at"] == "2026-10-20"
    assert entry["rating"] == 9
    assert entry["review"] == "Still a classic"

    repeated = authenticated_client.patch(
        f"/library/{item['id']}",
        json={"status": "watched", "watched_at": "2026-10-20"},
    )
    assert repeated.status_code == 200
    assert authenticated_client.get("/entries").json()["total"] == 1
    assert authenticated_client.get("/entries").json()["results"][0]["review"] == (
        "Still a classic"
    )

    deleted = authenticated_client.delete(f"/entries/{entry['id']}")
    assert deleted.status_code == 204
    restored = authenticated_client.get("/library").json()["results"][0]
    assert restored["status"] == "planned"
    assert restored["is_favorite"] is True
    assert authenticated_client.get("/watchlist").json()["total"] == 1


def test_adding_watched_library_item_requires_and_records_date(authenticated_client):
    film = {
        "kinopoisk_id": 604,
        "title": "The Matrix Reloaded",
        "year": 2003,
        "genres": ["Action", "Sci-Fi"],
    }
    missing_date = authenticated_client.post(
        "/library", json={"film": film, "status": "watched"}
    )
    assert missing_date.status_code == 422

    created = authenticated_client.post(
        "/library",
        json={
            "film": film,
            "status": "watched",
            "watched_at": "2026-10-21",
        },
    )
    assert created.status_code == 201
    assert created.json()["status"] == "watched"
    diary = authenticated_client.get("/entries")
    assert diary.status_code == 200
    assert diary.json()["total"] == 1
    assert diary.json()["results"][0]["watched_at"] == "2026-10-21"


def test_library_watch_after_previous_diary_entry_is_a_rewatch(authenticated_client):
    film = {
        "kinopoisk_id": 605,
        "title": "The Matrix Revolutions",
        "year": 2003,
        "genres": ["Action", "Sci-Fi"],
    }
    first = authenticated_client.post(
        "/entries",
        json={
            "film": film,
            "watched_at": "2026-10-20",
            "is_rewatch": False,
        },
    )
    assert first.status_code == 201
    user_film_id = authenticated_client.get("/library").json()["results"][0]["id"]

    planned = authenticated_client.patch(
        f"/library/{user_film_id}", json={"status": "planned"}
    )
    assert planned.status_code == 200
    second = authenticated_client.patch(
        f"/library/{user_film_id}",
        json={"status": "watched", "watched_at": "2026-11-20"},
    )
    assert second.status_code == 200

    entries = authenticated_client.get("/entries").json()["results"]
    assert len(entries) == 2
    rewatch = next(entry for entry in entries if entry["watched_at"] == "2026-11-20")
    assert rewatch["is_rewatch"] is True


def test_library_watch_earlier_than_existing_entry_is_not_a_rewatch(
    authenticated_client,
):
    film = {
        "kinopoisk_id": 606,
        "title": "The Matrix Earlier Viewing",
        "year": 1999,
        "genres": ["Action", "Sci-Fi"],
    }
    first = authenticated_client.post(
        "/entries",
        json={
            "film": film,
            "watched_at": "2026-10-20",
            "is_rewatch": False,
        },
    )
    assert first.status_code == 201
    user_film_id = authenticated_client.get("/library").json()["results"][0]["id"]

    planned = authenticated_client.patch(
        f"/library/{user_film_id}", json={"status": "planned"}
    )
    assert planned.status_code == 200
    earlier = authenticated_client.patch(
        f"/library/{user_film_id}",
        json={"status": "watched", "watched_at": "2026-09-20"},
    )
    assert earlier.status_code == 200

    entries = authenticated_client.get("/entries").json()["results"]
    first_viewing = next(
        entry for entry in entries if entry["watched_at"] == "2026-09-20"
    )
    assert first_viewing["is_rewatch"] is False