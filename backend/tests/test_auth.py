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


@pytest.mark.asyncio
async def test_google_oauth_redirect_and_exchange_flow(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    from urllib.parse import parse_qs, urlparse

    from app.core.config import get_settings

    # Unconfigured redirect flow returns 503
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "")
    get_settings.cache_clear()
    r = await client.get("/api/v1/auth/google/login", follow_redirects=False)
    assert r.status_code == 503

    # Configure redirect flow with production-like BACKEND_URL derivation
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-client-secret")
    monkeypatch.setenv("BACKEND_URL", "https://workflow-api.onrender.com")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "")
    monkeypatch.setenv("FRONTEND_URL", "https://workflow-4zli.netlify.app")
    get_settings.cache_clear()

    try:
        # 1. Login endpoint redirects to Google with state & derived callback URI
        login_resp = await client.get("/api/v1/auth/google/login", follow_redirects=False)
        assert login_resp.status_code == 307
        location = login_resp.headers["location"]
        assert location.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
        qs = parse_qs(urlparse(location).query)
        assert qs["client_id"] == ["test-client-id.apps.googleusercontent.com"]
        assert qs["redirect_uri"] == ["https://workflow-api.onrender.com/api/v1/auth/google/callback"]
        state = qs["state"][0]
        assert "oauth_state" in login_resp.cookies

        # 2. Cancelled sign-in redirects with error
        cancel_resp = await client.get(
            "/api/v1/auth/google/callback?error=access_denied", follow_redirects=False
        )
        assert cancel_resp.status_code == 307
        assert cancel_resp.headers["location"] == "https://workflow-4zli.netlify.app/signin?error=google_auth_failed"

        # 3. Tampered / mismatched state is rejected
        bad_state_resp = await client.get(
            "/api/v1/auth/google/callback?code=abc&state=tampered", follow_redirects=False
        )
        assert bad_state_resp.status_code == 307
        assert bad_state_resp.headers["location"] == "https://workflow-4zli.netlify.app/signin?error=invalid_oauth_state"

        # 4. Valid callback exchanges code, creates user, sets cookie & redirects with exchange code
        class _FakeResponse:
            def __init__(self, status_code: int, payload: dict):
                self.status_code = status_code
                self._payload = payload

            def json(self):
                return self._payload

        class _FakeAsyncClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, data=None):
                assert url == "https://oauth2.googleapis.com/token"
                assert data["code"] == "valid-auth-code"
                return _FakeResponse(200, {"access_token": "google-access-token"})

            async def get(self, url, headers=None):
                assert url == "https://www.googleapis.com/oauth2/v3/userinfo"
                assert headers["Authorization"] == "Bearer google-access-token"
                return _FakeResponse(
                    200,
                    {
                        "sub": "google-redirect-sub-999",
                        "email": "RedirectUser@Example.com",
                        "email_verified": True,
                        "name": "Redirect User",
                        "picture": "https://example.com/pic.png",
                    },
                )

        monkeypatch.setattr("app.api.v1.auth.httpx.AsyncClient", _FakeAsyncClient)

        cb_resp = await client.get(
            f"/api/v1/auth/google/callback?code=valid-auth-code&state={state}",
            follow_redirects=False,
        )
        assert cb_resp.status_code == 307
        cb_location = cb_resp.headers["location"]
        assert cb_location.startswith("https://workflow-4zli.netlify.app/auth/callback?code=")
        exchange_code = parse_qs(urlparse(cb_location).query)["code"][0]

        # 5. Exchange endpoint rejects invalid code and accepts valid code
        bad_ex = await client.post("/api/v1/auth/oauth/exchange", json={"code": "invalid-exchange-code"})
        assert bad_ex.status_code == 401

        ex_resp = await client.post("/api/v1/auth/oauth/exchange", json={"code": exchange_code})
        assert ex_resp.status_code == 200
        ex_data = ex_resp.json()
        assert ex_data["user"]["email"] == "redirectuser@example.com"
        assert ex_data["user"]["auth_provider"] == "google"
        assert "access_token" in ex_data

        # 6. Persistent session works via both cookie and Bearer token
        me_bearer = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {ex_data['access_token']}"},
        )
        assert me_bearer.status_code == 200
        assert me_bearer.json()["user"]["email"] == "redirectuser@example.com"
    finally:
        get_settings.cache_clear()
