import pytest
from httpx import AsyncClient

from app.core.config import Settings
from app.core.database import normalize_async_database_url


def test_normalize_neon_and_supabase_database_urls():
    neon_url = "postgresql://user:pass@ep-cool-host.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    norm, connect_args = normalize_async_database_url(neon_url)
    assert norm == "postgresql+asyncpg://user:pass@ep-cool-host.us-east-2.aws.neon.tech/neondb"
    assert connect_args == {"ssl": "require"}

    supabase_url = "postgres://postgres:secret@db.abcxyz.supabase.co:5432/postgres?sslmode=require"
    norm_supa, args_supa = normalize_async_database_url(supabase_url)
    assert norm_supa == "postgresql+asyncpg://postgres:secret@db.abcxyz.supabase.co:5432/postgres"
    assert args_supa == {"ssl": "require"}

    sqlite_url = "sqlite+aiosqlite:///./onespace_dev.db"
    norm_sq, args_sq = normalize_async_database_url(sqlite_url)
    assert norm_sq == sqlite_url
    assert args_sq == {"check_same_thread": False}


def test_cors_origins_parsing():
    s = Settings(
        APP_ENV="production",
        SECRET_KEY="a-very-strong-production-secret-key-for-testing-only",
        ENCRYPTION_KEY="AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        FRONTEND_URL="https://onespace.netlify.app/",
        ALLOWED_ORIGINS="https://preview--onespace.netlify.app, https://app.onespace.ai/",
    )
    assert "https://onespace.netlify.app" in s.cors_origins
    assert "https://preview--onespace.netlify.app" in s.cors_origins
    assert "https://app.onespace.ai" in s.cors_origins


@pytest.mark.asyncio
async def test_health_endpoint_safe(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data == {"status": "ok", "app": "OneSpace AI"}
