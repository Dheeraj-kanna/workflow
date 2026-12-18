from collections.abc import AsyncGenerator
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy models."""


def normalize_async_database_url(raw_url: str) -> tuple[str, dict]:
    """
    Normalize PostgreSQL URLs (including Neon / Supabase formats like
    postgres:// or postgresql://...?sslmode=require) for SQLAlchemy + asyncpg.
    Returns (normalized_url, connect_args).
    """
    url = raw_url.strip()
    if url.startswith("sqlite"):
        return url, {"check_same_thread": False}

    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]

    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    connect_args: dict = {}

    # asyncpg rejects sslmode/channel_binding query params; map sslmode to connect_args["ssl"]
    sslmode = query.pop("sslmode", [None])[0]
    query.pop("channel_binding", None)
    if sslmode and sslmode.lower() in ("require", "verify-ca", "verify-full"):
        connect_args["ssl"] = "require"

    new_query = urlencode({k: v[0] for k, v in query.items()}) if query else ""
    normalized = urlunparse(parsed._replace(query=new_query))
    return normalized, connect_args


def _make_engine():
    settings = get_settings()
    url, connect_args = normalize_async_database_url(settings.DATABASE_URL)
    is_sqlite = url.startswith("sqlite")

    engine_kwargs: dict = {
        "echo": False,
        "future": True,
        "connect_args": connect_args,
    }
    if not is_sqlite:
        # Production PostgreSQL pooling (safe for Neon/Supabase serverless idle timeouts)
        engine_kwargs.update(
            {
                "pool_pre_ping": True,
                "pool_recycle": 300,
                "pool_size": 5,
                "max_overflow": 10,
            }
        )

    engine = create_async_engine(url, **engine_kwargs)

    if is_sqlite:
        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = _make_engine()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Create tables directly if migrations haven't been run (development/tests only)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
