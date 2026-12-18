from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.providers.base import GenerationResponse


@pytest.mark.asyncio
async def test_coding_workspace_and_security_isolation(client: AsyncClient):
    # Register User A
    await client.post(
        "/api/v1/auth/register",
        json={"email": "usera@example.com", "name": "UserA", "password": "StrongPassword123!"},
    )
    await client.post(
        "/api/v1/providers/connections",
        json={"provider_slug": "openai", "api_key": "sk-usera-1234567890", "validate_live": False},
    )
    p_resp = await client.post("/api/v1/projects", json={"name": "UserA Private Project"})
    project_id = p_resp.json()["project"]["id"]

    # Path traversal must be rejected
    bad_file = await client.post(
        f"/api/v1/projects/{project_id}/files",
        json={"path": "../../etc/passwd", "content": "hacked"},
    )
    assert bad_file.status_code == 400

    # Valid file creation
    good_file = await client.post(
        f"/api/v1/projects/{project_id}/files",
        json={"path": "main.py", "content": "def add(a, b):\n    return a + b\n"},
    )
    assert good_file.status_code == 201
    file_id = good_file.json()["file"]["id"]

    # Generate AI code modification proposal
    with patch(
        "app.providers.openai_adapter.OpenAIAdapter.generate",
        new=AsyncMock(
            return_value=GenerationResponse(
                content="def add(a: int, b: int) -> int:\n    return a + b\n",
                provider_slug="openai",
                model_id="gpt-4o",
                input_tokens=50,
                output_tokens=20,
            )
        ),
    ):
        prop_resp = await client.post(
            f"/api/v1/projects/{project_id}/coding/proposals",
            json={
                "file_path": "main.py",
                "original_content": "def add(a, b):\n    return a + b\n",
                "instruction": "Add type annotations",
                "provider_slug": "openai",
                "model_id": "gpt-4o",
                "file_id": file_id,
            },
        )
    assert prop_resp.status_code == 201
    proposal = prop_resp.json()["proposal"]
    assert "a: int, b: int" in proposal["diff_text"]

    # Accept proposal and verify file updated
    res_resp = await client.post(
        f"/api/v1/projects/{project_id}/coding/proposals/{proposal['id']}/resolve",
        json={"accept": True},
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["proposal"]["status"] == "accepted"

    f_get = await client.get(f"/api/v1/projects/{project_id}/files/{file_id}")
    assert "-> int:" in f_get.json()["file"]["content"]

    # Register User B and verify strict cross-user isolation
    await client.post("/api/v1/auth/logout")
    await client.post(
        "/api/v1/auth/register",
        json={"email": "userb@example.com", "name": "UserB", "password": "StrongPassword123!"},
    )
    iso_proj = await client.get(f"/api/v1/projects/{project_id}")
    assert iso_proj.status_code == 404

    iso_file = await client.get(f"/api/v1/projects/{project_id}/files/{file_id}")
    assert iso_file.status_code == 404
