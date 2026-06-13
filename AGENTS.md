# DB-GPT AI Coding Guide

This repository is used as a secondary-development base. Work in a scope-first
way: inspect only the relevant modules, make small changes, and avoid broad
rewrites.

## Project Map

- `packages/dbgpt-core`: core framework primitives, including agent, RAG,
  model, storage, CLI, configuration, and utility abstractions.
- `packages/dbgpt-ext`: concrete extensions such as datasource connectors,
  RAG implementations, vector stores, and provider integrations.
- `packages/dbgpt-serve`: main business service modules. Start here for
  feature work in agents, apps, conversations, datasources, files, flows,
  models, prompts, RAG, evaluation, and feedback.
- `packages/dbgpt-app`: application assembly layer. It wires FastAPI routes,
  initialization, metadata migrations, components, and static frontend serving.
- `packages/dbgpt-client`: Python client SDK.
- `packages/dbgpt-sandbox`: sandbox/runtime support.
- `web`: Next.js frontend source.
- `configs`: runtime TOML profiles for providers, databases, models, RAG, and
  deployment variants.
- `docker` and `docker-compose.yml`: container build and deployment assets.
- `packages/dbgpt-app/src/dbgpt_app/static/web`: generated frontend export
  copied from `web/out`; do not hand-edit for product changes.

## Architecture

DB-GPT is a Python monorepo managed by `uv` plus a Next.js frontend.

Backend startup flows through `dbgpt start webserver`, then into
`packages/dbgpt-app/src/dbgpt_app/dbgpt_server.py`. The app creates a FastAPI
application, mounts routers from `dbgpt-app` and `dbgpt-serve`, initializes
metadata/database/model components, then serves the exported frontend.

Frontend API calls use `API_BASE_URL`. Route and asset subpath deployment uses
`BASE_PATH` in `web/next.config.js`.

## Development Rules

- Prefer changing source modules over generated output.
- For backend feature work, first locate the owning module under
  `packages/dbgpt-serve/src/dbgpt_serve`.
- Touch `packages/dbgpt-app` only for app startup, route mounting,
  initialization, static serving, or global behavior.
- Touch `packages/dbgpt-core` only when changing shared framework contracts.
- Touch `packages/dbgpt-ext` only for provider, datasource, storage, or RAG
  implementation details.
- Touch `web` for frontend behavior; rebuild static output instead of editing
  `packages/dbgpt-app/src/dbgpt_app/static/web` manually.
- Keep deployment-specific values in `configs/*.toml`, environment variables,
  Docker Compose, or Nginx config.
- Do not commit secrets, API keys, local database files, `.venv`, `.next`,
  `node_modules`, logs, or caches.
- Keep generated frontend assets in their own commit when they must be tracked.

## AI Coding Workflow

1. Read the request and identify the likely owning module.
2. Use targeted searches with `rg`; do not scan the whole repository unless
   needed.
3. Read the local caller/callee context around the target files.
4. Make the smallest change that matches existing style.
5. Add or update focused tests when behavior changes.
6. Run the narrowest useful verification first, then broaden only if risk
   justifies it.
7. Summarize changed source files separately from generated files.

## Common Commands

```bash
# Install/sync Python workspace dependencies
uv sync --all-packages --extra base --extra proxy_openai --extra rag --extra storage_chromadb --extra dbgpts

# Start webserver with a config profile
uv run dbgpt start webserver --config configs/dbgpt-proxy-siliconflow-mysql.toml

# Python formatting and linting
make fmt-check

# Python unit tests
make test

# Frontend development
cd web && yarn dev

# Frontend export for app static serving
cd web && BASE_PATH=/db-gpt API_BASE_URL=/db-gpt yarn compile
```

## Deployment Notes

The default webserver port is `5670`. For subpath deployment such as
`/db-gpt/`, build the frontend with:

```bash
BASE_PATH=/db-gpt API_BASE_URL=/db-gpt yarn compile
```

Nginx should use `^~ /db-gpt/` locations so project static assets are not
captured by global static-resource regex locations.
