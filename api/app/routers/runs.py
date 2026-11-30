import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterable
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.checks import BriefInput, run_checks
from app.db import SessionLocal, get_db
from app.llm import LLMClient, LLMError, TextDelta, Usage, get_llm_client
from app.llm.pricing import cost_usd
from app.models import Brief, CheckResult, PromptVersion, Run
from app.prompts import render_prompt
from app.schemas import RunCreate, RunOut

router = APIRouter(prefix="/runs", tags=["runs"])
logger = logging.getLogger("uvicorn.error")


@dataclass(frozen=True)
class RunRequest:
    brief_id: uuid.UUID
    prompt_version_id: uuid.UUID
    prompt: str
    model: str
    temperature: float
    brief: BriefInput


def load_run_request(body: RunCreate) -> RunRequest:
    """Validates ids and renders the prompt before the stream starts, so unknown ids get a
    real 404 instead of an error event inside a 200 stream. A plain function (not a yield
    dependency) with its own short-lived session; the stream opens its own."""
    with SessionLocal() as db:
        brief = db.get(Brief, body.brief_id)
        if brief is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Brief not found")
        version = db.get(PromptVersion, body.prompt_version_id)
        if version is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Prompt version not found")
        return RunRequest(
            brief_id=brief.id,
            prompt_version_id=version.id,
            prompt=render_prompt(version.template, brief),
            model=version.model,
            temperature=version.temperature,
            brief=BriefInput(
                channel=brief.channel,
                required_terms=list(brief.required_terms),
                banned_terms=list(brief.banned_terms),
                texts=[brief.name, brief.brand, brief.product, brief.audience, brief.tone],
            ),
        )


def _load_run(db: Session, run_id: uuid.UUID) -> Run | None:
    return db.scalar(select(Run).where(Run.id == run_id).options(selectinload(Run.checks)))


@router.post("", response_class=EventSourceResponse)
async def create_run(
    req: Annotated[RunRequest, Depends(load_run_request)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> AsyncIterable[ServerSentEvent]:
    """Generate copy for a brief with a prompt version, streamed as Server-Sent Events.

    Events, in order: `run` {run_id}, then `token` {text} per chunk, then either
    `result` (the stored run with its check results) or `error` {run_id, message}.
    The run row is written as `running` first and finalised as completed, failed, or
    cancelled (client disconnected). DB calls are synchronous; they are short and few.
    """
    # The session lives exactly as long as the stream, not the request handler.
    with SessionLocal() as db:
        run = Run(
            brief_id=req.brief_id,
            prompt_version_id=req.prompt_version_id,
            status="running",
        )
        db.add(run)
        db.commit()
        run_id = run.id

        chunks: list[str] = []
        usage: Usage | None = None
        started = time.perf_counter()
        finished = False

        def finish(**fields) -> None:
            nonlocal finished
            db.rollback()  # discard anything half-done before the final write
            stored = db.get(Run, run_id)
            for key, value in fields.items():
                setattr(stored, key, value)
            stored.raw_text = "".join(chunks)
            stored.latency_ms = round((time.perf_counter() - started) * 1000)
            db.commit()
            finished = True

        try:
            yield ServerSentEvent(event="run", data={"run_id": str(run_id)})

            try:
                async for event in llm.stream(
                    req.prompt, model=req.model, temperature=req.temperature
                ):
                    if isinstance(event, TextDelta):
                        chunks.append(event.text)
                        yield ServerSentEvent(event="token", data={"text": event.text})
                    else:
                        usage = event
            except LLMError as e:
                finish(status="failed", error=str(e))
                yield ServerSentEvent(
                    event="error", data={"run_id": str(run_id), "message": str(e)}
                )
                return

            output, results = run_checks("".join(chunks), req.brief)
            tokens_in = usage.tokens_in if usage else None
            tokens_out = usage.tokens_out if usage else None
            finish(
                status="completed",
                output_json=output.model_dump(by_alias=True) if output else None,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                cost_usd=cost_usd(req.model, tokens_in, tokens_out),
                checks=[
                    CheckResult(check_name=r.name, passed=r.passed, details_json=r.details_json())
                    for r in results
                ],
            )
            yield ServerSentEvent(event="result", data=RunOut.model_validate(_load_run(db, run_id)))

        except (asyncio.CancelledError, GeneratorExit):
            # Client went away. Record what we had, then let the cancellation continue.
            if not finished:
                finish(status="cancelled", error="Client disconnected before the run finished")
            raise
        except Exception as e:
            logger.exception("Run %s crashed", run_id)
            if not finished:
                finish(status="failed", error=f"Internal error: {type(e).__name__}")
                yield ServerSentEvent(
                    event="error", data={"run_id": str(run_id), "message": "Internal error"}
                )


@router.get("/{run_id}")
def get_run(run_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]) -> RunOut:
    run = _load_run(db, run_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Run not found")
    return RunOut.model_validate(run)


@router.get("")
def list_runs(
    db: Annotated[Session, Depends(get_db)],
    brief_id: uuid.UUID | None = None,
    prompt_version_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[RunOut]:
    query = select(Run).options(selectinload(Run.checks)).order_by(Run.created_at.desc())
    if brief_id is not None:
        query = query.where(Run.brief_id == brief_id)
    if prompt_version_id is not None:
        query = query.where(Run.prompt_version_id == prompt_version_id)
    return [RunOut.model_validate(r) for r in db.scalars(query.limit(limit))]
