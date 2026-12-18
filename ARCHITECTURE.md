# OneSpace AI — System Architecture

## 1. High-Level Overview

OneSpace AI is structured as a **modular monolith** backend (FastAPI + SQLAlchemy 2.0 + Pydantic v2) paired with a **Next.js App Router** frontend (TypeScript strict mode, Tailwind CSS, Zustand, TanStack Query, Monaco Editor).

```
┌──────────────────────────────────────────────────────────────────────┐
│                        Next.js 15 Frontend                           │
│  Public Pages │ App Shell │ AI Workspace │ Monaco IDE │ Analytics    │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ REST + SSE (HttpOnly Cookie + CSRF)
┌───────────────────────────────▼──────────────────────────────────────┐
│                        FastAPI Backend (/api/v1)                     │
│  ┌─────────────┐ ┌───────────────┐ ┌──────────────┐ ┌─────────────┐ │
│  │ Auth & User │ │ Provider Hub  │ │ Model Router │ │ Usage & Cost│ │
│  │  Service    │ │ & Registry    │ │ & Fallback   │ │   Service   │ │
│  └─────────────┘ └───────────────┘ └──────────────┘ └─────────────┘ │
│  ┌─────────────┐ ┌───────────────┐ ┌──────────────┐ ┌─────────────┐ │
│  │ Project &   │ │ Context       │ │ Coding IDE   │ │ Audit &     │ │
│  │ Conv Engine │ │ Engine (IP)   │ │ & Diff Svc   │ │ Notif Svc   │ │
│  └─────────────┘ └───────────────┘ └──────────────┘ └─────────────┘ │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
  PostgreSQL / SQLite     Encrypted Secrets       AI Provider APIs
  (18 Normalized Tables)  (Fernet AES-128-CBC)    (Gemini/OpenAI/Claude)
```

## 2. Backend Modular Services

1. **Authentication Service (`auth_service.py`):** Google OAuth 2.0 flow, local email/password auth (when `ENABLE_DEV_AUTH=true`), HMAC-signed HttpOnly session cookies, CSRF validation.
2. **User Management Service (`user_service.py`):** Profile, preferences, theme, fallback settings.
3. **Provider Connection Service (`provider_service.py`):** Fernet encryption/decryption of API keys, connection validation, masked key previews (`sk-...1234`), never returns plaintext keys.
4. **Model Registry Service (`model_registry_service.py`):** Provider definitions, model capabilities (vision, streaming, tools, context window), timestamped pricing tables.
5. **AI Conversation Engine (`conversation_service.py`):** Provider-independent normalized messages, branching/regeneration, safe partial-failure persistence.
6. **Project Management Service (`project_service.py`):** Projects, memberships, ownership enforcement.
7. **Context Management Engine (`context_engine.py`):** Token-budgeted context assembly combining user-approved instructions, project memory/decisions, relevant project files, and recent conversation history without overwriting user knowledge.
8. **Model Router (`model_router.py`):** Validates connection, capabilities, budget, prepares context, dispatches to adapter, records usage.
9. **Fallback Manager (`fallback_manager.py`):** Distinguishes rate-limit/outage/network errors from auth errors; selects compatible fallback models and emits notifications + switch events.
10. **Usage Tracking Service (`usage_service.py`):** Records input/output/cached tokens, actual vs. estimated costs, latency, and status.
11. **File Management Service (`file_service.py`):** Path-traversal-safe project file storage with size/extension validation.
12. **Coding Workspace Service (`coding_service.py`):** AI-assisted code generation/explanation/refactoring, unified diff proposals, explicit accept/reject workflow, and modification history.
13. **Notification Service (`notification_service.py`):** In-app notifications for model fallbacks, errors, and milestones.
14. **Security & Audit Service (`audit_service.py`):** Structured audit logging for auth, credential updates, file mutations, and model switches.

## 3. Universal Provider Abstraction

All provider adapters (`OpenAIAdapter`, `GeminiAdapter`, `AnthropicAdapter`) implement `BaseProviderAdapter`:
- `validate_connection(api_key)`
- `discover_models(api_key)`
- `generate(api_key, request)`
- `stream(api_key, request)`
- `normalize_error(exc)`

## 4. Security Architecture

- **At-Rest Encryption:** Provider API keys encrypted via `cryptography.fernet.Fernet` using `ENCRYPTION_KEY`.
- **Transport & Cookies:** `HttpOnly`, `SameSite=Lax`, `Secure` (in production) session cookies.
- **Data Isolation:** Every project, conversation, file, provider connection, and usage query scopes strictly by `current_user.id` and verifies ownership.
- **Safe File Paths:** Normalized relative paths; rejects `..`, absolute paths, and disallowed extensions.
