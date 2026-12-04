# AIPG fork — DOX + standards (AI Power Grid)

> This repo is **AI Power Grid's chat** (aipg.chat) — a fork of **Onyx** (upstream
> guidance preserved below). It's the user-facing chat product, pointed at the
> grid's own OpenAI-compatible `/v1` (dogfooding our own network).
>
> - **Inherit org engineering standards:** `aipg-documentation/engineering-standards/`
>   (core + `git.md` + `typescript.md` + `python.md`).
> - **Keep the fork rebasable:** isolate AIPG changes (branding, grid endpoint/keys,
>   deployment) and don't diverge from upstream Onyx structure without reason.
> - **Stack:** `backend/` (Onyx Python + Celery), `web/` (Onyx Next.js — has its own
>   `AGENTS.md`), `desktop/` (Electron — own `AGENTS.md`).
> - **No AI / co-author attribution** in commits (org rule).
> - Everything below the line is upstream Onyx's own guidance — follow it for general dev.

---

# PROJECT KNOWLEDGE BASE

This file provides guidance to AI agents when working with code in this repository.

## Purpose

AIPG's canonical chat, search, agent, and code-building application, forked from
Onyx and deployed at `aipg.chat`. The fork uses AI Power Grid as its dynamic
OpenAI-compatible model provider while retaining the broader Onyx application.

## Ownership

- `backend/` - FastAPI, database, workers, connectors, LLM/Grid integration,
  Craft/build sandbox, migrations, and tests. Owned by `backend/AGENTS.md`.
- `web/` - Next.js frontend. Owned by `web/AGENTS.md`.
- `docs/` - AIPG/Onyx architecture, Craft plans, and operator notes. Owned by
  `docs/AGENTS.md`.
- `deployment/`, `docker-compose*.yml`, `install.sh` - runtime packaging and
  deployment surfaces.
- `cli/`, `mobile/`, `widget/`, `extensions/` - auxiliary clients and embedded
  surfaces; governed here unless a closer guide is added.

## Local Contracts

- Inherit org engineering standards from
  `../aipg-documentation/engineering-standards/` while preserving compatible
  upstream Onyx conventions below.
- Keep AIPG fork changes isolated and rebase-friendly. Generic product behavior
  belongs upstream where possible; Grid provider/auth/branding changes remain
  clearly attributable to this fork.
- `AIPG_GRID_API_BASE` uses the canonical `https://api.aipowergrid.io/v1` API.
  Model availability is reconciled from Grid; never restore Horde `/api/v2`.
- `AIPG_GRID_API_KEY` is the server-only bounded `aipg-chat` service key. Chat
  exchanges stable, namespaced Chat-local subjects for short-lived Core user
  tokens and caches them only in backend memory. Google ID tokens and
  Core-issued SIWE proofs are sent server-to-server to Core, which owns proof
  verification and account linking. Chat never accepts a browser-supplied app
  subject. End-user inference requires a non-anonymous Chat session so every
  request carries a delegated Core identity; free allowances and purchased
  credits are owned and enforced by Core, never by a browser counter.
  `AIPG_CHAT_INSTANCE_ID` separates non-user system calls.
- `AUTH_TYPE=basic` intentionally supports Google, wallet, and email together.
  Google is enabled only when both `GOOGLE_OAUTH_CLIENT_ID` and
  `GOOGLE_OAUTH_CLIENT_SECRET` are present; Core's `aipg-chat` service policy
  must allow that exact client ID and `aipg.chat` as its SIWE domain. The Google
  web client uses `https://aipg.chat` as its JavaScript origin and
  `https://aipg.chat/auth/oauth/callback` as its redirect URI. The latter is a
  Next route that proxies FastAPI; do not register an `/api/...` callback.
- Secrets, session credentials, connector tokens, Grid keys, and sandbox access
  tokens never enter client bundles, docs, or logs.
- Craft/build execution is an untrusted-code boundary. Preserve auth, project
  ownership, network isolation, egress/IMDS controls, quotas, and cleanup.

## Work Guidance

- Read the nearest backend/web/docs guide and the detailed upstream guidance in
  this file before editing.
- AIPG provider changes require config, model reconciliation, image generation,
  frontend model UX, deployment env, and tests to stay aligned.
- Meaningful fork behavior changes require a DOX pass before completion.

## Verification

- AIPG's Python unit, type-check, and database workflows use GitHub-hosted Ubuntu runners;
  the upstream RunsOn fleet and S3 cache are not available to this fork.
  The same test commands and hash-verified requirements remain mandatory.
  Migration tests use the existing disposable Postgres Compose service directly
  from Docker Hub rather than the upstream private ECR image cache.
  `aipg-backend-image.yml` builds the real Linux/amd64 runtime Dockerfile without
  private runners or registry credentials, verifies packaged billing-source
  hashes, and imports the affected modules as the application user offline.
  It is build evidence only: it does not publish a release artifact or replace
  deployment, account-attribution, or live billing canaries.
  An offline packaged-application smoke also verifies the real basic-auth
  dependency rejects anonymous account/image-recovery reads and chat naming,
  and that recovery refuses POST. A dedicated Redis fixture shares only
  network-isolated loopback for the anonymous-access policy flag. It skips
  startup lifespan, overrides no auth dependency, and supplies no production credentials.
  The hosted Python job also runs the Grid image HTTP stand-in regression:
  real SDK calls, no paid jobs or private services. It checks single-shot
  submission, delegated-header isolation and redirect rejection.
  Other inherited integration workflows still require their own infrastructure;
  queued checks are not successful checks or production verification.
- Backend gates are documented in `backend/AGENTS.md` and the testing sections
  below.
- Frontend gates are documented in `web/AGENTS.md`.
- Run `pre-commit run --all-files` for broad changes when the environment is
  available.

## Child DOX Index

- [backend/AGENTS.md](backend/AGENTS.md) - backend, migrations, workers, Grid
  integration, and Craft security boundary.
- [web/AGENTS.md](web/AGENTS.md) - frontend standards and tests.
- [docs/AGENTS.md](docs/AGENTS.md) - plans, architecture, and operator notes.
- [desktop/AGENTS.md](desktop/AGENTS.md) - packaged desktop application.
- [cli/AGENTS.md](cli/AGENTS.md) - Go CLI, TUI, PAT storage, and SSH service.
- [mobile/AGENTS.md](mobile/AGENTS.md) - standalone Expo mobile client.
- [widget/AGENTS.md](widget/AGENTS.md) - embeddable Lit chat widget and its
  browser-visible credential boundary.
- [extensions/AGENTS.md](extensions/AGENTS.md) - browser extensions and their
  privileged host/page access.
- [tools/AGENTS.md](tools/AGENTS.md) - repository developer tooling, including
  the `ods` command.
- [loadtest/AGENTS.md](loadtest/AGENTS.md) - isolated Locust workloads and mock
  LLM server.
- [examples/AGENTS.md](examples/AGENTS.md) - non-production integration examples.

## AIPG identity

This repo is the **AIPG fork of Onyx** (upstream project name below), deployed as
**aipg.chat** — the current, canonical AI Power Grid chat surface (it supersedes the
Open WebUI fork in `../grid-chat-new`). It talks to the Grid through the OpenAI-compatible
`/v1` API. Keep the fork rebase-friendly: isolate AIPG-specific changes; the generic Onyx
guidance below still applies to the underlying codebase.

## KEY NOTES

- Python deps live in a `uv`-managed virtualenv at `.venv` (repo root). If it doesn't exist yet, create it \
  with `uv sync --frozen`, then `source .venv/bin/activate`.
- Unit tests must not require or inspect a real provider key. Use mocks or
  dedicated synthetic integration credentials; never print or copy secrets from
  the root `.env` into commands, prompts, fixtures, or logs.
- If a local development fixture explicitly seeds `a@example.com` / `a`, it may
  be used only against `http://localhost:3000`; never try fixture credentials on
  a deployed environment.
- You should assume that all Onyx services are running. To verify, you can check the `backend/log` directory to
  make sure we see logs coming out from the relevant service.
- To connect to the Postgres database, use: `docker exec -it onyx-relational_db-1 psql -U postgres -c "<SQL>"`
- When making calls to the backend, always go through the frontend. E.g. make a call to `http://localhost:3000/api/persona` not `http://localhost:8080/api/persona`
- Put ALL db operations under the `backend/onyx/db` / `backend/ee/onyx/db` directories. Don't run queries
  outside of those directories.

## Project Overview

**Onyx** (formerly Danswer) is an open-source Gen-AI and Enterprise Search platform that connects to company documents, apps, and people. It features a modular architecture with both Community Edition (MIT licensed) and Enterprise Edition offerings.

### Background Workers (Celery)

Onyx uses Celery for asynchronous task processing with multiple specialized workers:

#### Worker Types

1. **Primary Worker** (`celery_app.py`)

   - Coordinates core background tasks and system-wide operations
   - Handles connector management, document sync, pruning, and periodic checks
   - Runs with 4 threads concurrency
   - Tasks: connector deletion, vespa sync, pruning, LLM model updates, user file sync

2. **Docfetching Worker** (`docfetching`)

   - Fetches documents from external data sources (connectors)
   - Spawns docprocessing tasks for each document batch
   - Implements watchdog monitoring for stuck connectors
   - Configurable concurrency (default from env)

3. **Docprocessing Worker** (`docprocessing`)

   - Processes fetched documents through the indexing pipeline:
     - Upserts documents to PostgreSQL
     - Chunks documents and adds contextual information
     - Embeds chunks via model server
     - Writes chunks to Vespa vector database
     - Updates document metadata
   - Configurable concurrency (default from env)

4. **Light Worker** (`light`)

   - Handles lightweight, fast operations
   - Tasks: vespa metadata sync, connector deletion, doc permissions upsert, checkpoint cleanup, index attempt cleanup
   - Higher concurrency for quick tasks

5. **Heavy Worker** (`heavy`)

   - Handles resource-intensive operations
   - Tasks: connector pruning, document permissions sync, external group sync, CSV generation
   - Runs with 4 threads concurrency

6. **Monitoring Worker** (`monitoring`)

   - System health monitoring and metrics collection
   - Monitors Celery queues, process memory, and system status
   - Single thread (monitoring doesn't need parallelism)
   - Cloud-specific monitoring tasks

7. **User File Processing Worker** (`user_file_processing`)

   - Processes user-uploaded files
   - Handles user file indexing and project synchronization
   - Configurable concurrency

8. **Beat Worker** (`beat`)
   - Celery's scheduler for periodic tasks
   - Uses DynamicTenantScheduler for multi-tenant support
   - Schedules tasks like:
     - Indexing checks (every 15 seconds)
     - Connector deletion checks (every 20 seconds)
     - Vespa sync checks (every 20 seconds)
     - Pruning checks (every 20 seconds)
     - Monitoring tasks (every 5 minutes)
     - Cleanup tasks (hourly)

#### Key Features

- **Thread-based Workers**: All workers use thread pools (not processes) for stability
- **Tenant Awareness**: Multi-tenant support with per-tenant task isolation. There is a
  middleware layer that automatically finds the appropriate tenant ID when sending tasks
  via Celery Beat.
- **Task Prioritization**: High, Medium, Low priority queues
- **Monitoring**: Built-in heartbeat and liveness checking
- **Failure Handling**: Automatic retry and failure recovery mechanisms
- **Redis Coordination**: Inter-process communication via Redis
- **PostgreSQL State**: Task state and metadata stored in PostgreSQL

#### Important Notes

**Defining Tasks**:

- Always use `@shared_task` rather than `@celery_app`
- Put tasks under `background/celery/tasks/` or `ee/background/celery/tasks`
- Never enqueue a task without an expiration. Always supply `expires=` when
  sending tasks, either from the beat schedule or directly from another task. It
  should never be acceptable to submit code which enqueues tasks without an
  expiration, as doing so can lead to unbounded task queue growth.

**Defining APIs**:
When creating new FastAPI APIs, do NOT use the `response_model` field. Instead, just type the
function.

**Testing Updates**:
If you make any updates to a celery worker and you want to test these changes, you will need
to ask me to restart the celery worker. There is no auto-restart on code-change mechanism.

**Task Time Limits**:
Since all tasks are executed in thread pools, the time limit features of Celery are silently
disabled and won't work. Timeout logic must be implemented within the task itself.

### Code Quality

```bash
# Install and run pre-commit hooks
pre-commit install
pre-commit run --all-files
```

NOTE: Always make sure everything is strictly typed (both in Python and Typescript).

## Architecture Overview

### Technology Stack

- **Backend**: Python 3.13, FastAPI, SQLAlchemy, Alembic, Celery
- **Frontend**: Next.js 15+, React 18, TypeScript, Tailwind CSS
- **Database**: PostgreSQL with Redis caching
- **Search**: Vespa vector database
- **Auth**: OAuth2, SAML, multi-provider support
- **AI/ML**: LangChain, LiteLLM, multiple embedding models

### Directory Structure

```
backend/
├── onyx/
│   ├── auth/                    # Authentication & authorization
│   ├── chat/                    # Chat functionality & LLM interactions
│   ├── connectors/              # Data source connectors
│   ├── db/                      # Database models & operations
│   ├── document_index/          # Vespa integration
│   ├── federated_connectors/    # External search connectors
│   ├── llm/                     # LLM provider integrations
│   └── server/                  # API endpoints & routers
├── ee/                          # Enterprise Edition features
├── alembic/                     # Database migrations
└── tests/                       # Test suites

web/
├── src/app/                     # Next.js app router pages
├── src/components/              # Reusable React components
└── src/lib/                     # Utilities & business logic
```

## Frontend Standards

Frontend standards for the `web/` and `desktop/` projects live in `web/AGENTS.md`.

## Database & Migrations

### Running Migrations

```bash
# Standard migrations
alembic upgrade head

# Multi-tenant (Enterprise)
alembic -n schema_private upgrade head
```

### Creating Migrations

```bash
# Create migration
alembic revision -m "description"

# Multi-tenant migration
alembic -n schema_private revision -m "description"
```

Write the migration manually and place it in the file that alembic creates when running the above command.

## Testing Strategy

First, activate the virtualenv: `source .venv/bin/activate`. If `.venv` doesn't exist yet, create it first with `uv sync --frozen`.

There are 4 main types of tests within Onyx:

### Model choice for tests that make real LLM calls

When a test makes a real LLM call (e.g. External Dependency Unit / integration tests
that hit a live provider), use the cheap-and-fast tier for each provider:

- **OpenAI**: `gpt-5-mini` (never `gpt-4o` / `gpt-4o-mini`)
- **Anthropic**: `claude-haiku-4-5`

### Unit Tests

These should not assume any Onyx/external services are available to be called.
Interactions with the outside world should be mocked using `unittest.mock`. Generally, only
write these for complex, isolated modules e.g. `citation_processing.py`.

To run them:

```bash
pytest -xv backend/tests/unit
```

### External Dependency Unit Tests

These tests assume that all external dependencies of Onyx are available and callable (e.g. Postgres, Redis,
MinIO/S3, Vespa are running + OpenAI can be called + any request to the internet is fine + etc.).

However, the actual Onyx containers are not running and with these tests we call the function to test directly.
We can also mock components/calls at will.

The goal with these tests are to minimize mocking while giving some flexibility to mock things that are flakey,
need strictly controlled behavior, or need to have their internal behavior validated (e.g. verify a function is called
with certain args, something that would be impossible with proper integration tests).

A great example of this type of test is `backend/tests/external_dependency_unit/connectors/confluence/test_confluence_group_sync.py`.

To run them:

```bash
python -m dotenv -f .vscode/.env run -- pytest backend/tests/external_dependency_unit
```

### Integration Tests

Standard integration tests. Every test in `backend/tests/integration` runs against a real Onyx deployment. We cannot
mock anything in these tests. Prefer writing integration tests (or External Dependency Unit Tests if mocking/internal
verification is necessary) over any other type of test.

Tests are parallelized at a directory level.

When writing integration tests, make sure to check the root `conftest.py` for useful fixtures + the `backend/tests/integration/common_utils` directory for utilities. Prefer (if one exists), calling the appropriate Manager
class in the utils over directly calling the APIs with a library like `requests`. Prefer using fixtures rather than
calling the utilities directly (e.g. do NOT create admin users with
`admin_user = UserManager.create(name="admin_user")`, instead use the `admin_user` fixture).

A great example of this type of test is `backend/tests/integration/tests/streaming_endpoints/test_chat_stream.py`.

To run them:

```bash
python -m dotenv -f .vscode/.env run -- pytest backend/tests/integration
```

### Playwright (E2E) Tests

These tests are an even more complete version of the Integration Tests mentioned above. Has all services of Onyx
running, _including_ the Web Server.

Use these tests for anything that requires significant frontend <-> backend coordination.

Tests are located at `web/tests/e2e`. Tests are written in TypeScript.

To run them:

```bash
bunx playwright test <TEST_NAME>
```

For shared fixtures, best practices, and detailed guidance, see `backend/tests/README.md`.

## Logs

When (1) writing integration tests or (2) doing live tests (e.g. curl / playwright) you can get access
to logs via the `backend/log/<service_name>_debug.log` file. All Onyx services (api_server, web_server, celery_X)
will be tailing their logs to this file.

## Security Considerations

- Never commit API keys or secrets to repository
- Use encrypted credential storage for connector credentials
- Follow RBAC patterns for new features
- Implement proper input validation with Pydantic models
- Use parameterized queries to prevent SQL injection

## AI/LLM Integration

- Multiple LLM providers supported via LiteLLM
- Configurable models per feature (chat, search, embeddings)
- Streaming support for real-time responses
- Token management and rate limiting
- Custom prompts and agent actions

### Tracing — every LLM invocation must be tagged

Every LLM, embedding, rerank, image-generation, voice (STT/TTS), and intent-classification call must open a generation span tagged with a value from the `LLMFlow` registry in `backend/onyx/tracing/flows.py`. Use one of:

- `llm_generation_span(llm=..., flow=LLMFlow.X, input_messages=...)` for calls going through an `LLM` subclass.
- `traced_llm_call(flow=LLMFlow.X, model=..., provider=..., input_messages=...)` for direct provider SDK / `litellm` / model_server HTTP calls that bypass the `LLM` abstraction.

Rules:

1. Add a new `LLMFlow` enum value before instrumenting a new operation. Don't pass raw strings.
2. Flow tags name the **operation** (e.g. `IMAGE_EDIT`, `RERANK`) — not the provider. Provider lives in `model_config["model_provider"]`.
3. The auto-wrap fallback in `onyx/llm/tracing_wrap.py` emits `LLMFlow.UNTAGGED_INVOKE` / `UNTAGGED_STREAM` for calls that reach `LLM.invoke` / `LLM.stream` without an explicit span. These sentinels are visible in dashboards and indicate missing instrumentation — fix the call site, don't rely on the fallback.

## Creating a Plan

When creating a plan in the `plans` directory, make sure to include at least these elements:

**Issues to Address**
What the change is meant to do.

**Important Notes**
Things you come across in your research that are important to the implementation.

**Implementation strategy**
How you are going to make the changes happen. High level approach.

**Tests**
What unit (use rarely), external dependency unit, integration, and playwright tests you plan to write to
verify the correct behavior. Don't overtest. Usually, a given change only needs one type of test.

Do NOT include these: _Timeline_, _Rollback plan_

This is a minimal list - feel free to include more. Do NOT write code as part of your plan.
Keep it high level. You can reference certain files or functions though.

Before writing your plan, make sure to do research. Explore the relevant sections in the codebase.

## Error Handling

**Always raise `OnyxError` from `onyx.error_handling.exceptions` instead of `HTTPException`.
Never hardcode status codes or use `starlette.status` / `fastapi.status` constants directly.**

A global FastAPI exception handler converts `OnyxError` into a JSON response with the standard
`{"error_code": "...", "detail": "..."}` shape. This eliminates boilerplate and keeps error
handling consistent across the entire backend.

```python
from onyx.error_handling.error_codes import OnyxErrorCode
from onyx.error_handling.exceptions import OnyxError

# ✅ Good
raise OnyxError(OnyxErrorCode.NOT_FOUND, "Session not found")

# ✅ Good — no extra message needed
raise OnyxError(OnyxErrorCode.UNAUTHENTICATED)

# ✅ Good — upstream service with dynamic status code
raise OnyxError(OnyxErrorCode.BAD_GATEWAY, detail, status_code_override=upstream_status)

# ❌ Bad — using HTTPException directly
raise HTTPException(status_code=404, detail="Session not found")

# ❌ Bad — starlette constant
raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
```

Available error codes are defined in `backend/onyx/error_handling/error_codes.py`. If a new error
category is needed, add it there first — do not invent ad-hoc codes.

**Upstream service errors:** When forwarding errors from an upstream service where the HTTP
status code is dynamic (comes from the upstream response), use `status_code_override`:

```python
raise OnyxError(OnyxErrorCode.BAD_GATEWAY, detail, status_code_override=e.response.status_code)
```

## Best Practices

In addition to the other content in this file, best practices for contributing
to the codebase can be found in the "Engineering Best Practices" section of
`CONTRIBUTING.md`. Understand its contents and follow them.
