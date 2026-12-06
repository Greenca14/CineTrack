import asyncio
import csv
from datetime import timedelta
from io import StringIO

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
        f"sqlite+aiosqlite:///{tmp_path / 'entries-test.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as session:
            user = User(
                email="diary@example.com",
                username="diary_user",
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
    access_token = create_token(
        user_id, "access", timedelta(minutes=5)
    )
    with TestClient(app) as test_client:
        test_client.headers["Authorization"] = f"Bearer {access_token}"
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def film_payload():
    return {
        "kinopoisk_id": 603,
        "title": "The Matrix",
        "original_title": "The Matrix",
        "year": 1999,
        "poster_url": "https://example.test/matrix.jpg",
        "genres": ["Action", "Sci-Fi"],
        "runtime": 136,
        "description": "A film description",
        "rating_kp": 8.5,
        "rating_imdb": 8.7,
    }


def test_entries_crud_and_date_filter(authenticated_client):
    payload = {
        "film": film_payload(),
        "rating": 9,
        "review": "Still a classic",
        "watched_at": "2026-10-20",
        "is_rewatch": True,
    }
    created = authenticated_client.post("/entries", json=payload)
    assert created.status_code == 201
    entry = created.json()
    assert entry["film"]["kinopoisk_id"] == 603
    assert entry["rating"] == 9
    watched_library = authenticated_client.get(
        "/library", params={"status": "watched"}
    )
    assert watched_library.status_code == 200
    assert watched_library.json()["total"] == 1

    duplicate = authenticated_client.post("/entries", json=payload)
    assert duplicate.status_code == 409

    listed = authenticated_client.get(
        "/entries", params={"watched_from": "2026-10-20", "watched_to": "2026-10-21"}
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    updated = authenticated_client.patch(
        f"/entries/{entry['id']}", json={"rating": 10, "review": None}
    )
    assert updated.status_code == 200
    assert updated.json()["rating"] == 10
    assert updated.json()["review"] is None

    deleted = authenticated_client.delete(f"/entries/{entry['id']}")
    assert deleted.status_code == 204
    assert authenticated_client.get("/entries").json()["total"] == 0
    restored_library = authenticated_client.get(
        "/library", params={"status": "not_watched"}
    )
    assert restored_library.status_code == 200
    assert restored_library.json()["total"] == 1


def test_csv_export_is_filtered_and_safe_for_spreadsheets(authenticated_client):
    payload = {
        "film": film_payload(),
        "rating": 8,
        "review": "=1+1",
        "watched_at": "2026-10-20",
        "is_rewatch": False,
    }
    assert authenticated_client.post("/entries", json=payload).status_code == 201

    response = authenticated_client.get(
        "/entries/export",
        params={"watched_from": "2026-10-20", "watched_to": "2026-10-20"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]

    rows = list(csv.DictReader(StringIO(response.text)))
    assert len(rows) == 1
    assert rows[0]["kinopoisk_id"] == "603"
    assert rows[0]["review"] == "'=1+1"


def test_csv_import_round_trip_is_idempotent(authenticated_client):
    content = (
        "\ufeffkinopoisk_id,title,original_title,year,rating,review,watched_at,"
        "is_rewatch,genres\r\n"
        '603,The Matrix,The Matrix,1999,9,"A quote, review",2026-10-20,'
        'True,"Action, Sci-Fi"\r\n'
    ).encode("utf-8")
    files = {"file": ("diary.csv", content, "text/csv")}

    imported = authenticated_client.post("/entries/import", files=files)
    assert imported.status_code == 200
    assert imported.json() == {"imported": 1, "skipped": 0, "rows": 1}
    watched_library = authenticated_client.get(
        "/library", params={"status": "watched"}
    )
    assert watched_library.status_code == 200
    assert watched_library.json()["total"] == 1

    repeated = authenticated_client.post(
        "/entries/import",
        files={"file": ("diary.csv", content, "text/csv")},
    )
    assert repeated.status_code == 200
    assert repeated.json() == {"imported": 0, "skipped": 1, "rows": 1}
    planned = authenticated_client.patch(
        f"/library/{watched_library.json()['results'][0]['id']}",
        json={"status": "planned"},
    )
    assert planned.status_code == 200
    repeated = authenticated_client.post(
        "/entries/import",
        files={"file": ("diary.csv", content, "text/csv")},
    )
    assert repeated.status_code == 200
    assert repeated.json() == {"imported": 0, "skipped": 1, "rows": 1}
    assert (
        authenticated_client.get("/library").json()["results"][0]["status"]
        == "planned"
    )

    entries = authenticated_client.get("/entries").json()["results"]
    assert len(entries) == 1
    assert entries[0]["review"] == "A quote, review"
    assert entries[0]["film"]["genres"] == ["Action", "Sci-Fi"]


def test_deleting_one_of_multiple_watches_keeps_watched_status(authenticated_client):
    dates = ["2026-10-20", "2026-11-20"]
    entries = []
    for watched_at in dates:
        response = authenticated_client.post(
            "/entries",
            json={
                "film": film_payload(),
                "watched_at": watched_at,
                "is_rewatch": watched_at != dates[0],
            },
        )
        assert response.status_code == 201
        entries.append(response.json())

    deleted = authenticated_client.delete(f"/entries/{entries[0]['id']}")
    assert deleted.status_code == 204
    watched_library = authenticated_client.get(
        "/library", params={"status": "watched"}
    )
    assert watched_library.json()["total"] == 1

    deleted = authenticated_client.delete(f"/entries/{entries[1]['id']}")
    assert deleted.status_code == 204
    restored_library = authenticated_client.get(
        "/library", params={"status": "not_watched"}
    )
    assert restored_library.json()["total"] == 1


def test_csv_import_rejects_invalid_file_without_partial_changes(authenticated_client):
    content = (
        b"kinopoisk_id,title,original_title,year,rating,review,watched_at,"
        b"is_rewatch,genres\n"
        b"603,The Matrix,The Matrix,1999,9,valid,2026-10-20,true,Action\n"
        b"604,Other,Other,2020,11,invalid,not-a-date,false,Drama\n"
    )
    response = authenticated_client.post(
        "/entries/import",
        files={"file": ("diary.csv", content, "text/csv")},
    )
    assert response.status_code == 422
    assert authenticated_client.get("/entries").json()["total"] == 0