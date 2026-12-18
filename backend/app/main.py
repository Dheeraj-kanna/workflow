from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import (
    audit,
    auth,
    chat,
    coding,
    conversations,
    files,
    models,
    notifications,
    projects,
    providers,
    usage,
    users,
)
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, init_db
from app.services.model_registry_service import seed_providers_and_models


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.APP_ENV == "development":
        await init_db()
    async with AsyncSessionLocal() as db:
        await seed_providers_and_models(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="OneSpace AI — Unified Multi-Provider AI Workspace API",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def safe_global_exception_handler(_request: Request, _exc: Exception):
        # Never expose internal stack traces to API consumers
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred."},
        )

    @app.get("/health")
    async def health():
        return {"status": "ok", "app": settings.APP_NAME}

    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(providers.router, prefix=api_prefix)
    app.include_router(models.router, prefix=api_prefix)
    app.include_router(projects.router, prefix=api_prefix)
    app.include_router(conversations.router, prefix=api_prefix)
    app.include_router(chat.router, prefix=api_prefix)
    app.include_router(usage.router, prefix=api_prefix)
    app.include_router(files.router, prefix=api_prefix)
    app.include_router(coding.router, prefix=api_prefix)
    app.include_router(notifications.router, prefix=api_prefix)
    app.include_router(audit.router, prefix=api_prefix)

    return app


app = create_app()
