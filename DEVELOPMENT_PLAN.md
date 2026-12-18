# OneSpace AI — Development Plan

## Phase 0: Workspace Inspection & Technical Foundation
- [x] Inspect available runtimes (`uv` Python 3.12, Node 26, npm 11)
- [x] Initialize Git repository and directory layout
- [x] Create `README.md`, `ARCHITECTURE.md`, `DEVELOPMENT_PLAN.md`, `DEV_LOG.md`, `.env.example`, `docker-compose.yml`

## Phase 1: Foundation (Database, Auth, Core API)
- [x] Backend `pyproject.toml`, config, security (Fernet + JWT/Session + PBKDF2)
- [x] 18+ normalized SQLAlchemy models + Alembic migrations
- [x] Auth endpoints (Google OAuth + local dev auth + session management)
- [x] User settings & ownership middleware

## Phase 2: AI Provider Engine & Model Registry
- [x] Universal `BaseProviderAdapter` & `ProviderRegistry`
- [x] Official OpenAI, Google Gemini, Anthropic Claude adapters (streaming SSE + usage + error normalization)
- [x] Provider connection CRUD + validation + encrypted storage
- [x] Seeded Model Registry with capabilities & timestamped pricing

## Phase 3: Project Intelligence & Context Engine
- [x] Project CRUD, instructions, project memory/decisions
- [x] Conversation & normalized message persistence
- [x] Context Management Engine (token-budgeted assembly, file context, cross-model conversion)
- [x] File upload & management service

## Phase 4: Intelligent Model Router & Fallback Manager
- [x] Model Router (Manual & Assisted Automatic modes)
- [x] Fallback Manager (rate-limit/outage/network detection, compatibility check, switch events, notifications)
- [x] SSE Streaming Chat endpoint integrated with Router, Context Engine, and Usage Tracker

## Phase 5: Token & Usage Intelligence
- [x] Usage ledger & cost calculation (actual vs. estimated labeling)
- [x] Analytics aggregations (total, provider-wise, model-wise, daily, request history, error history)

## Phase 6: Browser-Based AI Coding Workspace
- [x] Safe project file tree CRUD + search
- [x] AI code generation, explanation, refactoring, diff proposal
- [x] Accept/reject diff workflow + modification history
- [x] Monaco Editor + Diff Viewer + AI Assistant UI

## Phase 7: Frontend Application, Testing, Security Audit & Release
- [x] Design system (dark default + light theme, purple/blue/neutral accents)
- [x] All 6 public pages + 11 authenticated pages (covering all 18 required routes/views)
- [x] Backend Pytest suite (auth, providers, conversations, context, router/fallback, usage, IDE, security)
- [x] Frontend Vitest unit tests + Playwright E2E spec
- [x] Production build verification (`next build`) & Ruff lint check
