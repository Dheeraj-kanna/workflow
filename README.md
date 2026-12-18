# OneSpace AI

**Every AI. One Workspace.**

OneSpace AI is a unified multi-provider AI workspace and browser-based AI development environment. Connect your own AI provider API keys (Google Gemini, OpenAI, Anthropic Claude), organize work into persistent projects, switch models mid-conversation without losing project context, monitor token usage and costs transparently, and edit code in a browser-based Monaco IDE with AI-assisted diff reviews.

## Core Principles

- **Project Ownership:** Projects, conversations, files, and instructions belong to OneSpace AI—never to a single AI provider.
- **Cross-Model Context:** Switch between Gemini, OpenAI, and Claude inside the same project with intelligent context preparation.
- **Security First:** Provider API keys are encrypted at rest with Fernet (`ENCRYPTION_KEY`) and never returned to the browser.
- **Transparent Usage:** Tracks provider-reported vs. estimated tokens and costs separately without fabricating quotas.

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLAlchemy)

```bash
cd backend
cp ../.env.example .env
uv venv --python 3.12
uv pip install -e ".[dev]"
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Next.js + Tailwind + Monaco)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

### 3. Docker Compose (PostgreSQL + Redis + Backend + Frontend)

```bash
cp .env.example .env
docker compose up --build
```

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Development Plan](DEVELOPMENT_PLAN.md)
- [Development Log](DEV_LOG.md)
