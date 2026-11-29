import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.dependencies import get_redis
from app.db.base import Base
from app.db.session import get_db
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
def client(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'auth-test.db'}")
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


def test_cors_preflight_for_vite_fallback_port(client):
    test_client, _ = client

    response = test_client.options(
        "/auth/register",
        headers={
            "Origin": "http://localhost:5174",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5174"


def test_auth_01(client):
    test_client, _ = client

    response = test_client.post("/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "password123",
    })
    login = test_client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "password123",
    })
    refresh_token = login.cookies.get("refresh_token")
    assert response.status_code == 201
    assert login.status_code == 200
    assert login.json()["access_token"] is not None
    assert refresh_token is not None

@pytest.mark.parametrize(
    "email, username, password",
    [
        ("test", "testuser", "password123"),
        ("test@example.com", "te", "password123"),
        ("test@example.com", "testuser", "pass")
    ]
)
def test_auth_02(client, email, username, password):
    test_client, _ = client

    response = test_client.post("/auth/register", json={
        "email": email,
        "username": username,
        "password": password,
    })
    assert response.status_code == 422

    response = test_client.post("/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "password123",
    })
    assert response.status_code == 201

    response = test_client.post("/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "password123",
    })
    assert response.status_code == 409
@pytest.mark.parametrize(
    "email, password",
    [
        ("test@example.com", "pass"),
        ("test@example.ru", "password123")
    ]
)
def test_auth_03(client, email, password):
    test_client, _ = client

    response = test_client.post("/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "password123",
    })
    assert response.status_code == 201

    login_response = test_client.post("/auth/login", json={
        "email": email,
        "password": password,
    })
    refresh_token = login_response.cookies.get("refresh_token")
    access_token = login_response.json().get("access_token")
    assert login_response.status_code == 401
    assert login_response.json()["detail"] == "Incorrect email or password"
    assert access_token is None
    assert refresh_token is None

def test_auth_04(client):
    test_client, _ = client

    response = test_client.post("/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "password123",
    })
    assert response.status_code == 201

    login_response = test_client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "password123",
    })
    refresh_session = test_client.post("/auth/refresh")

    assert login_response.status_code == 200
    assert refresh_session.status_code == 200

    logout_response = test_client.post("/auth/logout")
    assert logout_response.status_code == 204
    assert test_client.cookies.get("refresh_token") is None

    refresh_session = test_client.post("/auth/refresh")
    assert refresh_session.status_code == 401


def test_swagger_token_endpoint_accepts_form_data(client):
    """The Swagger "Authorize" dialog posts form data to /auth/token."""
    test_client, _ = client
    test_client.post(
        "/auth/register",
        json={
            "email": "swagger@example.com",
            "username": "swaggeruser",
            "password": "password123",
        },
    )

    response = test_client.post(
        "/auth/token",
        data={"username": "swagger@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert token
    assert (
        test_client.get(
            "/entries", headers={"Authorization": f"Bearer {token}"}
        ).status_code
        == 200
    )

    wrong = test_client.post(
        "/auth/token",
        data={"username": "swagger@example.com", "password": "wrong-password"},
    )
    assert wrong.status_code == 401
