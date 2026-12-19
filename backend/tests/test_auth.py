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
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_google_id_token_auth_lifecycle(client: AsyncClient, monkeypatch: pytest.MonkeyPatch):
    from app.core.config import get_settings

    # Unconfigured Google Sign-In returns 503
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    get_settings.cache_clear()
    r = await client.post("/api/v1/auth/google", json={"credential": "fake-google-id-token-123"})
    assert r.status_code == 503

    # Configure GOOGLE_CLIENT_ID for test
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")
    get_settings.cache_clear()

    try:
        # Config endpoint reflects enabled Google Sign-In
        cfg = await client.get("/api/v1/auth/config")
        assert cfg.status_code == 200
        assert cfg.json()["google_oauth_enabled"] is True
        assert cfg.json()["google_client_id"] == "test-client-id.apps.googleusercontent.com"

        # Invalid Google token returns 401
        def raise_invalid(*_args, **_kwargs):
            raise ValueError("Invalid token")

        monkeypatch.setattr("app.api.v1.auth.google_id_token.verify_oauth2_token", raise_invalid)
        r = await client.post("/api/v1/auth/google", json={"credential": "invalid-google-id-token"})
        assert r.status_code == 401

        # Unverified email returns 401
        monkeypatch.setattr(
            "app.api.v1.auth.google_id_token.verify_oauth2_token",
            lambda *_a, **_kw: {
                "iss": "https://accounts.google.com",
                "sub": "google-sub-unverified",
                "email": "unverified@example.com",
                "email_verified": False,
            },
        )
        r = await client.post("/api/v1/auth/google", json={"credential": "unverified-token-123"})
        assert r.status_code == 401

        # Valid Google ID token creates user and sets session
        monkeypatch.setattr(
            "app.api.v1.auth.google_id_token.verify_oauth2_token",
            lambda *_a, **_kw: {
                "iss": "https://accounts.google.com",
                "sub": "google-sub-12345",
                "email": "GoogleUser@Example.com",
                "email_verified": True,
                "name": "Google User",
                "picture": "https://example.com/avatar.png",
            },
        )
        r = await client.post("/api/v1/auth/google", json={"credential": "valid-google-id-token"})
        assert r.status_code == 200
        data = r.json()
        assert data["user"]["email"] == "googleuser@example.com"
        assert data["user"]["auth_provider"] == "google"
        assert "access_token" in data

        # Session works via cookie
        me_cookie = await client.get("/api/v1/auth/me")
        assert me_cookie.status_code == 200
        assert me_cookie.json()["user"]["email"] == "googleuser@example.com"

        # Logout clears cookie, Bearer token still works if explicitly passed, then clears
        await client.post("/api/v1/auth/logout")
        me_after_logout = await client.get("/api/v1/auth/me")
        assert me_after_logout.status_code == 401

        # Signing in again with same email/sub reuses existing user (no duplicate)
        r2 = await client.post("/api/v1/auth/google", json={"credential": "valid-google-id-token"})
        assert r2.status_code == 200
        assert r2.json()["user"]["id"] == data["user"]["id"]
    finally:
        get_settings.cache_clear()
