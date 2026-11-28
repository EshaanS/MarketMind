# MarketMind

An evaluation platform for AI-generated marketing copy. It answers one question:
**did this prompt or model change make the copy better or worse?**

Every generation is stored, checked automatically, and rated by humans in a blind arena.
See [PLAN.md](PLAN.md) for the full design and phase plan.

> Status: Phase 0 — repo split, Postgres, migrations and a health check are in place.
> The home page still runs the original v1 insight generator.

## Layout

| Path | What | Stack |
|---|---|---|
| `web/` | Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind 4 |
| `api/` | Backend, sole owner of the database | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, pytest |
| `docker-compose.yml` | Local Postgres 16 | Docker |

The browser talks to the API directly (CORS), so streaming responses do not pass
through a Next.js server function.

## Prerequisites

- Node.js 20+
- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 for you)
- Docker Desktop

## First-time setup

```bash
# 1. Env files (both are git-ignored)
cp api/.env.example api/.env
cp web/.env.example web/.env.local      # add GEMINI_API_KEY for the v1 generator

# 2. Dependencies
cd api && uv sync && cd ..
cd web && npm install && cd ..
```

## Run it

Three terminals, from the repo root:

```bash
# 1. Database (host port 5433, so it won't clash with a local Postgres on 5432)
docker compose up -d --wait

# 2. API on http://localhost:8000  (docs at /docs)
cd api
uv run alembic upgrade head
uv run uvicorn app.main:app --reload

# 3. Web on http://localhost:3000
cd web
npm run dev
```

The home page shows **API ok · DB ok** when everything is connected.
Stop the database (`docker compose stop db`) and it switches to **DB down**, because `/health` returns 503.

## Tests and checks

```bash
cd api && uv run pytest && uv run ruff check .
cd web && npm run lint && npm run build
```

The healthy-database test is skipped if Postgres isn't running.

## Migrations

```bash
cd api
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```
