import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_auth_lifecycle(client: AsyncClient):
    # Unauthenticated request must fail
    r = await client.get("/api/v1/auth/me")
    assert r.status_code == 401

    # Register user
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "name": "Alice", "password": "StrongPassword123!"},
    )
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "alice@example.com"

    # Authenticated /me works via cookie
    r = await client.get("/api/v1/auth/me")
    assert r.status_code == 200
    assert r.json()["user"]["name"] == "Alice"

    # Logout clears session
    r = await client.post("/api/v1/auth/logout")
    assert r.status_code == 200

    r = await client.get("/api/v1/auth/me")
    assert r.status_code == 401

    # Wrong password fails
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert r.status_code == 401

    # Correct password succeeds
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword123!"},
    )
    assert r.status_code == 200
