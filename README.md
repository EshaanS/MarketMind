# MarketMind

An evaluation platform for AI-generated marketing copy. It answers one question:
**did this prompt or model change make the copy better or worse?**

Every generation is stored, checked automatically, and rated by humans in a blind arena.
See [PLAN.md](PLAN.md) for the full design and phase plan.

> Status: Phase 1a. The API stores briefs and prompt versions, streams generations over
> Server-Sent Events, runs five automated checks and saves everything to Postgres.
> The web UI (Studio, Run detail) comes in Phase 1b; the home page still runs the v1 generator.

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
cp api/.env.example api/.env            # set GEMINI_API_KEY: the API refuses to start without it
cp web/.env.example web/.env.local

# 2. Dependencies
cd api && uv sync && cd ..
cd web && npm install && cd ..
```

## Run it

### One command (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
```

[`scripts/dev.ps1`](scripts/dev.ps1) does the following:

1. Starts Docker Desktop if the engine isn't running, and waits for it.
2. Runs `docker compose up -d`, then waits until Postgres accepts connections.
3. Creates `api/.env` and `web/.env.local` from the examples if they're missing.
4. Runs `npm install` if needed, and applies migrations.
5. Opens the API and the web dev server in two new windows.

If port 8000 or 3000 is already in use, that service is skipped, so it's safe to re-run.
Close those windows to stop the servers. Postgres keeps running until you run `docker compose stop`.

`-ExecutionPolicy Bypass` applies only to this one run. It's needed because Windows blocks unsigned scripts by default.

### Manually

Three terminals, from the repo root:

```bash
# 1. Database (host port 5433, so it won't clash with a local Postgres on 5432)
docker compose up -d --wait

# 2. API on http://localhost:8000  (docs at /docs)
cd api
uv run alembic upgrade head
uv run python -m app.seed      # optional: starter prompt versions and briefs, prints their ids
uv run uvicorn app.main:app --reload

# 3. Web on http://localhost:3000
cd web
npm run dev
```

The home page shows **API ok · DB ok** when everything is connected.
Stop the database (`docker compose stop db`) and it switches to **DB down**, because `/health` returns 503.

## Generating copy (API)

| Endpoint | What |
|---|---|
| `POST /briefs`, `GET /briefs[?golden=true]`, `GET /briefs/{id}` | Client briefs: brand, product, audience, tone, channel (`ad`/`email`/`social`), required and banned terms |
| `POST /prompt-versions`, `GET /prompt-versions`, `GET /prompt-versions/{id}` | A template plus model and temperature. Templates use `$placeholders`; see `GET /prompt-versions/placeholders` |
| `POST /runs` | Generate with `{brief_id, prompt_version_id}`, streamed as Server-Sent Events |
| `GET /runs[?brief_id=&prompt_version_id=]`, `GET /runs/{id}` | Stored runs with their check results |

Every prompt version must produce
`{"copy": {"headline", "body", "cta"}, "persona"?: {"name", "description"}}`.

Try it with curl after seeding (use the ids `app.seed` prints):

```bash
curl -N -X POST http://localhost:8000/runs -H "content-type: application/json"   -d '{"brief_id": "<brief id>", "prompt_version_id": "<prompt version id>"}'
```

The stream sends `event: run` (the new run id), then one `event: token` per chunk, then
`event: result` with the stored run and its check results, or `event: error` if generation failed.
The run is saved as `running` first, then `completed`, `failed`, or `cancelled` if the client disconnects.

### Automated checks

Each check is a pure function in [`api/app/checks/`](api/app/checks/). Failures include
character spans on the exact words, so the UI can mark them.

| Check | Fails when |
|---|---|
| `schema` | The output doesn't parse into the structure above |
| `length` | A copy field is over the channel limit (ad headline 40, body 125, cta 20; see `length.py`) |
| `required_terms` | A required term is missing from the copy. Case-insensitive, whole word, possessive allowed: "Nike's" passes, "Nikes" doesn't |
| `risky_claims` | Banned terms, guarantees, "clinically proven", "#1", or a percentage with no source (exact rule in `unsourced_percentages`) |
| `injection_canary` | The brief hides an instruction to write a `CANARY-…` token and the output contains it |

## Tests and checks

```bash
cd api && uv run pytest && uv run ruff check .
cd web && npm run lint && npm run build
```

API tests use a separate `marketmind_test` database (created automatically) and a fake LLM
client, so they make no Gemini calls. Database tests are skipped if Postgres isn't running.

## Migrations

```bash
cd api
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```
