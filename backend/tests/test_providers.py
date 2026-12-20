from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_provider_connections_and_masking(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "prov@example.com", "name": "ProviderUser", "password": "StrongPassword123!"},
    )

    # List providers & models
    p_resp = await client.get("/api/v1/providers")
    assert p_resp.status_code == 200
    slugs = {p["slug"] for p in p_resp.json()["providers"]}
    assert {"openai", "gemini", "anthropic"}.issubset(slugs)

    m_resp = await client.get("/api/v1/models")
    assert m_resp.status_code == 200
    assert len(m_resp.json()["models"]) >= 6

    # Connect OpenAI with mocked live validation
    secret_key = "sk-test-super-secret-key-9876543210"
    with patch(
        "app.providers.openai_adapter.OpenAIAdapter.validate_connection",
        new=AsyncMock(return_value=(True, None)),
    ):
        c_resp = await client.post(
            "/api/v1/providers/connections",
            json={"provider_slug": "openai", "api_key": secret_key, "validate_live": True},
        )
    assert c_resp.status_code == 201
    conn = c_resp.json()["connection"]
    assert conn["status"] == "connected"
    assert secret_key not in str(conn)
    assert conn["masked_key"] == "sk-t...3210"

    # Invalid API key is rejected with 400 and never saved as a successful connection
    with patch(
        "app.providers.gemini_adapter.GeminiAdapter.validate_connection",
        new=AsyncMock(return_value=(False, "Invalid Gemini API key.")),
    ):
        bad_resp = await client.post(
            "/api/v1/providers/connections",
            json={"provider_slug": "gemini", "api_key": "AIza-bad-key-1234", "validate_live": True},
        )
    assert bad_resp.status_code == 400
    assert "Invalid Gemini API key." in bad_resp.json()["detail"]

    # Reconnecting / updating an existing provider replaces the encrypted credential
    new_key = "sk-test-updated-secret-key-55556666"
    with patch(
        "app.providers.openai_adapter.OpenAIAdapter.validate_connection",
        new=AsyncMock(return_value=(True, None)),
    ):
        upd_resp = await client.post(
            "/api/v1/providers/connections",
            json={"provider_slug": "openai", "api_key": new_key, "validate_live": True},
        )
    assert upd_resp.status_code == 201
    assert upd_resp.json()["connection"]["masked_key"] == "sk-t...6666"

    # Disconnect works
    del_resp = await client.delete(f"/api/v1/providers/connections/{conn['id']}")
    assert del_resp.status_code == 200
