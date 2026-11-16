import asyncio
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models.entry import Entry
from app.db.models.film import Film
from app.db.models.user import User
from app.db.session import get_db
from app.main import app


@pytest.fixture
def client_with_diary(tmp_path):
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'profile-test.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as session:
            user = User(
                email="public@example.com",
                username="movie_fan",
                password_hash="must-not-be-public",
            )
            first_film = Film(
                kinopoisk_id=101,
                title="First film",
                genres=["Sci-Fi", "Action"],
            )
            second_film = Film(
                kinopoisk_id=102,
                title="Second film",
                genres=["Drama"],
            )
            session.add_all([user, first_film, second_film])
            await session.flush()
            session.add_all(
                [
                    Entry(
                        user_id=str(user.id),
                        film_id=first_film.id,
                        rating=8,
                        watched_at=date(2025, 1, 1),
                    ),
                    Entry(
                        user_id=str(user.id),
                        film_id=first_film.id,
                        rating=10,
                        watched_at=date(2025, 1, 3),
                        is_rewatch=True,
                    ),
                    Entry(
                        user_id=str(user.id),
                        film_id=second_film.id,
                        watched_at=date(2025, 3, 2),
                    ),
                ]
            )
            await session.commit()

    asyncio.run(setup_database())

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_public_profile_excludes_private_fields(client_with_diary):
    response = client_with_diary.get("/users/movie_fan")
    assert response.status_code == 200
    profile = response.json()
    assert profile["username"] == "movie_fan"
    assert profile["total_films"] == 2
    assert profile["followers_count"] == 0
    assert "email" not in profile
    assert "password_hash" not in profile


def test_user_stats_aggregate_diary(client_with_diary):
    response = client_with_diary.get("/users/movie_fan/stats")
    assert response.status_code == 200
    stats = response.json()
    assert stats["total_films"] == 2
    assert stats["total_views"] == 3
    assert stats["average_rating"] == 9.0
    assert stats["rating_distribution"]["8"] == 1
    assert stats["rating_distribution"]["10"] == 1
    assert stats["heatmap"] == [
        {"date": "2025-01-01", "count": 1},
        {"date": "2025-01-03", "count": 1},
        {"date": "2025-03-02", "count": 1},
    ]
    assert stats["monthly"] == [
        {"month": "2025-01", "count": 2},
        {"month": "2025-02", "count": 0},
        {"month": "2025-03", "count": 1},
    ]
    assert stats["top_genres"] == [
        {"name": "Action", "count": 2},
        {"name": "Sci-Fi", "count": 2},
        {"name": "Drama", "count": 1},
    ]


def test_unknown_profile_returns_404(client_with_diary):
    assert client_with_diary.get("/users/missing").status_code == 404
    assert client_with_diary.get("/users/missing/stats").status_code == 404