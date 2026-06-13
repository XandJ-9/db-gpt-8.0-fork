# AI Coding Secondary Development Guide

This document defines the working baseline for AI-assisted secondary
development of this DB-GPT repository. It is intentionally high level; do not
use it as a substitute for reading the specific files involved in a task.

## Baseline Summary

The project is DB-GPT `0.8.0`, organized as a Python `uv` workspace with a
Next.js frontend. It is suitable as a secondary-development base, but it has a
wide surface area, so changes should be scoped by module ownership.

Primary runtime:

- Backend: FastAPI, uvicorn, SQLAlchemy-style metadata storage, TOML runtime
  profiles.
- Frontend: Next.js 13, React 18, Ant Design, MUI, AntV, React Flow, Monaco,
  Tailwind.
- Deployment: Docker Compose, MySQL metadata database, Nginx reverse proxy.

## Main Architecture

### Backend Layers

- `dbgpt-core`
  - Core contracts and reusable framework pieces.
  - Includes agent framework, RAG abstractions, model cluster interfaces,
    storage abstractions, CLI, configuration, and common utilities.
  - Treat this as a shared-kernel package. Changes here have large blast
    radius.

- `dbgpt-ext`
  - Concrete implementations plugged into core contracts.
  - Includes datasource integrations, RAG implementations, storage backends,
    vector stores, and provider adapters.
  - Use this package for provider or integration work.

- `dbgpt-serve`
  - Main domain and application service package.
  - Important submodules include `agent`, `conversation`, `datasource`,
    `dbgpts`, `evaluate`, `feedback`, `file`, `flow`, `libro`, `model`,
    `prompt`, and `rag`.
  - Most product features should start here.

- `dbgpt-app`
  - Application composition package.
  - Owns webserver startup, route mounting, initialization, static frontend
    serving, metadata migrations, built-in examples, and built-in skills.
  - Use this only when changing application wiring or global startup behavior.

### Frontend Layer

- `web`
  - Next.js source of truth for UI changes.
  - API clients live under `web/client/api` and utility axios clients under
    `web/utils`.
  - Built static files are exported to `web/out`, then copied into
    `packages/dbgpt-app/src/dbgpt_app/static/web`.

### Runtime Configuration

- `configs/*.toml`
  - Runtime profiles for model providers, local models, metadata database,
    RAG storage, and service ports.
  - Prefer adding a new config profile over hardcoding environment-specific
    behavior.

- `docker-compose.yml`
  - Default MySQL + DB-GPT deployment.

- `nginx/`
  - Local reverse-proxy snippets. For subpath deployments, keep DB-GPT
    locations precise and higher priority than generic static-resource regexes.

## Source Of Truth Rules

- Backend source of truth: `packages/*/src`.
- Frontend source of truth: `web`.
- Runtime profile source of truth: `configs`.
- Generated frontend output:
  - `web/out`
  - `web/.next`
  - `packages/dbgpt-app/src/dbgpt_app/static/web`

Do not manually edit generated frontend output for product behavior. Change
`web`, rebuild, and keep generated output isolated if it must be committed.

## Development Constraints

1. Scope first.
   - Identify the owning module before editing.
   - Use `rg` and targeted file reads.
   - Avoid whole-repository code reading for routine tasks.

2. Respect module ownership.
   - Feature API or business behavior: `dbgpt-serve`.
   - Startup, initialization, static serving: `dbgpt-app`.
   - Shared abstractions: `dbgpt-core`.
   - Provider/storage/datasource implementation: `dbgpt-ext`.
   - UI behavior: `web`.

3. Avoid broad refactors.
   - Preserve existing naming and patterns.
   - Do not introduce new framework choices without an explicit reason.
   - Avoid changing public API shapes unless the task requires it.

4. Keep configuration external.
   - Provider keys, database addresses, model names, proxy subpaths, and
     deployment ports belong in TOML profiles, env vars, Compose, or Nginx.

5. Protect local work.
   - The repository may contain generated files and local deployment edits.
   - Do not revert unrelated changes.
   - Separate source commits from generated asset commits.

6. Verify narrowly.
   - For backend logic, prefer focused unit tests or targeted pytest modules.
   - For frontend logic, run lint/build only when the touched area justifies it.
   - For deployment edits, validate config syntax and request paths.

## Secondary Development Norms

Use this sequence for most tasks:

1. Classify the task.
   - Backend feature, frontend feature, provider integration, deployment,
     configuration, data model, migration, or generated asset update.

2. Locate the owner.
   - Search for the route, API client, service class, config key, or UI text.

3. Read only local context.
   - Read the target file, neighboring service/model/schema files, and tests.

4. Make the smallest coherent change.
   - Prefer local helpers and existing patterns.
   - Add abstractions only when repeated complexity is real.

5. Verify.
   - Run the cheapest meaningful command.
   - Record any verification not run and why.

6. Document operational impact.
   - Note config changes, env vars, migrations, ports, or rebuild steps.

## Subpath Deployment Convention

The project is expected to support access under `/db-gpt/`.

Frontend build convention:

```bash
cd web
BASE_PATH=/db-gpt API_BASE_URL=/db-gpt yarn compile
```

Nginx convention:

- Use `location ^~ /db-gpt/` for DB-GPT.
- Add explicit `^~ /db-gpt/_next/` for Next.js assets.
- Avoid exposing a broad root `/_next/` unless this server hosts only DB-GPT.
- If a generated asset still references `/_next/static/css/antd-output/`,
  either fix the frontend generation or add a narrow Nginx fallback for that
  exact path.

## Commit Hygiene

Recommended commit grouping:

- Source change commit: Python/TypeScript/config source files.
- Generated frontend commit: `packages/dbgpt-app/src/dbgpt_app/static/web`.
- Deployment commit: Docker, Nginx, and environment documentation.

Avoid mixing generated hash churn with business logic in the same commit.

## Quick Commands

```bash
# Backend dependency sync
uv sync --all-packages --extra base --extra proxy_openai --extra rag --extra storage_chromadb --extra dbgpts

# Start backend
uv run dbgpt start webserver --config configs/dbgpt-proxy-siliconflow-mysql.toml

# Python checks
make fmt-check
make test

# Frontend dev
cd web && yarn dev

# Frontend static export for subpath deployment
cd web && BASE_PATH=/db-gpt API_BASE_URL=/db-gpt yarn compile

# Docker Compose deployment
SILICONFLOW_API_KEY="$SILICONFLOW_API_KEY" docker compose up -d
```

## First Tasks Before Heavy Development

- Decide whether generated frontend output should be tracked in normal feature
  commits.
- Create a clean secondary-development branch from the current baseline.
- Put local deployment changes, especially Nginx subpath behavior, in a
  dedicated commit.
- Add task-specific smoke tests as the first real feature areas are modified.
