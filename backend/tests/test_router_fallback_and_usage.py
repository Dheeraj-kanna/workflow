from collections.abc import AsyncGenerator
from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.providers.base import ProviderError, StreamChunk


async def _mock_openai_stream_success(*_args, **_kwargs) -> AsyncGenerator[StreamChunk, None]:
    yield StreamChunk(delta_text="Hello ")
    yield StreamChunk(delta_text="from OneSpace!")
    yield StreamChunk(delta_text="", is_final=True, input_tokens=120, output_tokens=25)


async def _mock_openai_rate_limit(*_args, **_kwargs) -> AsyncGenerator[StreamChunk, None]:
    raise ProviderError("OpenAI rate limit reached.", "openai", "rate_limit", 429, fallback_eligible=True)
    yield  # pragma: no cover


async def _mock_gemini_fallback_stream(*_args, **_kwargs) -> AsyncGenerator[StreamChunk, None]:
    yield StreamChunk(delta_text="Fallback Gemini reply.")
    yield StreamChunk(delta_text="", is_final=True, input_tokens=130, output_tokens=18)


@pytest.mark.asyncio
async def test_chat_streaming_fallback_and_usage(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "router@example.com", "name": "RouterUser", "password": "StrongPassword123!"},
    )

    # Connect OpenAI & Gemini (skip live network validation)
    await client.post(
        "/api/v1/providers/connections",
        json={"provider_slug": "openai", "api_key": "sk-openai-mock-12345678", "validate_live": False},
    )
    await client.post(
        "/api/v1/providers/connections",
        json={"provider_slug": "gemini", "api_key": "AIza-gemini-mock-12345678", "validate_live": False},
    )

    # Create project, instruction, memory, file, and conversation
    p_resp = await client.post(
        "/api/v1/projects",
        json={"name": "Context Test Project", "description": "Testing cross-model context"},
    )
    assert p_resp.status_code == 201
    project_id = p_resp.json()["project"]["id"]

    await client.post(
        f"/api/v1/projects/{project_id}/instructions",
        json={"title": "Style", "content": "Always respond concisely."},
    )
    await client.post(
        f"/api/v1/projects/{project_id}/memory",
        json={"memory_type": "decision", "title": "DB", "content": "Use PostgreSQL.", "is_pinned": True},
    )
    await client.post(
        f"/api/v1/projects/{project_id}/files",
        json={"path": "src/app.py", "content": "print('hello onespace')"},
    )

    conv_resp = await client.post(
        "/api/v1/conversations",
        json={"project_id": project_id, "title": "Arch Discussion", "provider_slug": "openai", "model_id": "gpt-4o"},
    )
    conv_id = conv_resp.json()["conversation"]["id"]

    # 1. Normal streaming request
    with patch("app.providers.openai_adapter.OpenAIAdapter.stream", side_effect=_mock_openai_stream_success):
        s_resp = await client.post(
            "/api/v1/chat/stream",
            json={"conversation_id": conv_id, "prompt": "Check src/app.py please"},
        )
    assert s_resp.status_code == 200
    assert "Hello " in s_resp.text
    assert "from OneSpace!" in s_resp.text

    # 2. Gemini 2.5 Flash routes strictly to GeminiAdapter (never OpenAI)
    with patch("app.providers.gemini_adapter.GeminiAdapter.stream", side_effect=_mock_gemini_fallback_stream) as gem_mock:
        g_resp = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": conv_id,
                "prompt": "Route to Gemini",
                "provider_slug": "gemini",
                "model_id": "gemini-2.5-flash",
            },
        )
    assert g_resp.status_code == 200
    assert "Fallback Gemini reply." in g_resp.text
    assert gem_mock.call_args.args[1].model_id == "gemini-2.5-flash"

    # 3. With default auto_fallback_enabled=False, errors return original provider error without switching
    with patch("app.providers.openai_adapter.OpenAIAdapter.stream", side_effect=_mock_openai_rate_limit):
        no_fb_resp = await client.post(
            "/api/v1/chat/stream",
            json={"conversation_id": conv_id, "prompt": "Should not fallback", "provider_slug": "openai", "model_id": "gpt-4o"},
        )
    assert no_fb_resp.status_code == 200
    assert '"type": "error"' in no_fb_resp.text
    assert "[openai/gpt-4o] OpenAI rate limit reached." in no_fb_resp.text
    assert '"type": "fallback"' not in no_fb_resp.text

    # 4. Explicitly enable auto_fallback_enabled=True -> rate-limit triggers fallback to Gemini
    await client.patch("/api/v1/users/me/settings", json={"auto_fallback_enabled": True})
    with (
        patch("app.providers.openai_adapter.OpenAIAdapter.stream", side_effect=_mock_openai_rate_limit),
        patch("app.providers.gemini_adapter.GeminiAdapter.stream", side_effect=_mock_gemini_fallback_stream),
    ):
        fb_resp = await client.post(
            "/api/v1/chat/stream",
            json={"conversation_id": conv_id, "prompt": "Continue with fallback", "provider_slug": "openai", "model_id": "gpt-4o"},
        )
    assert fb_resp.status_code == 200
    assert '"type": "fallback"' in fb_resp.text
    assert "Fallback Gemini reply." in fb_resp.text

    # Verify usage analytics & switch events & notifications were recorded
    u_resp = await client.get("/api/v1/usage/analytics")
    assert u_resp.status_code == 200
    assert u_resp.json()["summary"]["total_requests"] >= 3  # 1 success + 1 failed + 1 fallback_success

    sw_resp = await client.get("/api/v1/usage/switches")
    assert len(sw_resp.json()["switches"]) >= 1
    assert sw_resp.json()["switches"][0]["was_automatic"] is True

    n_resp = await client.get("/api/v1/notifications")
    assert len(n_resp.json()["notifications"]) >= 1
