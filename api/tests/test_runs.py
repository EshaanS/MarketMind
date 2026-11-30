import asyncio
import json
import uuid

import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.llm import get_llm_client
from app.llm.fake import FakeClient
from app.main import app
from app.models import CheckResult, Run
from app.routers.runs import create_run, load_run_request
from app.schemas import RunCreate
from tests import factories

GOOD_OUTPUT = json.dumps(
    {
        "copy": {
            "headline": "Nike Pegasus: run your first half",
            "body": "Cushioned, steady and built for long Sunday miles.",
            "cta": "Find your pair",
        },
        "persona": {"name": "Priya", "description": "Training for her first half marathon"},
    }
)


@pytest.fixture
def fake_llm():
    fake = FakeClient(GOOD_OUTPUT, chunk_size=10)
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


@pytest.fixture
def ids(client):
    brief = client.post("/briefs", json=factories.brief()).json()
    version = client.post(
        "/prompt-versions", json=factories.prompt_version(model="gemini-3.5-flash-lite")
    ).json()
    return {"brief_id": brief["id"], "prompt_version_id": version["id"]}


def stream_events(client, payload) -> list[tuple[str, dict]]:
    """POST /runs and parse the SSE stream into (event, data) pairs."""
    events, event = [], None
    with client.stream("POST", "/runs", json=payload) as res:
        assert res.status_code == 200
        assert res.headers["content-type"].startswith("text/event-stream")
        for line in res.iter_lines():
            if line.startswith("event: "):
                event = line.removeprefix("event: ")
            elif line.startswith("data: "):
                events.append((event, json.loads(line.removeprefix("data: "))))
                event = None
    return events


def test_stream_sends_run_then_tokens_then_result(client, fake_llm, ids):
    events = stream_events(client, ids)
    names = [name for name, _ in events]
    assert names[0] == "run"
    assert names[-1] == "result"
    assert set(names[1:-1]) == {"token"}
    assert "".join(data["text"] for name, data in events if name == "token") == GOOD_OUTPUT

    result = events[-1][1]
    assert result["id"] == events[0][1]["run_id"]
    assert result["status"] == "completed"
    assert {c["check_name"]: c["passed"] for c in result["checks"]} == {
        "injection_canary": True,
        "length": True,
        "required_terms": True,
        "risky_claims": True,
        "schema": True,
    }


def test_run_is_persisted_completed_with_check_results(client, fake_llm, ids):
    events = stream_events(client, ids)
    run_id = uuid.UUID(events[0][1]["run_id"])

    # A fresh session, independent of the one the stream used.
    with SessionLocal() as db:
        run = db.get(Run, run_id)
        assert run.status == "completed"
        assert run.raw_text == GOOD_OUTPUT
        assert run.output_json["copy"]["cta"] == "Find your pair"
        assert (run.tokens_in, run.tokens_out) == (120, 60)
        assert run.cost_usd is not None and run.cost_usd > 0
        assert run.latency_ms is not None
        assert run.error is None
        checks = db.scalars(select(CheckResult).where(CheckResult.run_id == run_id)).all()
        assert sorted(c.check_name for c in checks) == [
            "injection_canary",
            "length",
            "required_terms",
            "risky_claims",
            "schema",
        ]


def test_prompt_is_rendered_from_the_brief_and_version(client, fake_llm, ids):
    stream_events(client, ids)
    [call] = fake_llm.calls
    assert "Write ad copy for Nike: Pegasus 41 road running shoe." in call["prompt"]
    assert call["model"] == "gemini-3.5-flash-lite"
    assert call["temperature"] == 0.5


def test_failed_checks_carry_spans(client, ids):
    risky = json.dumps(
        {"copy": {"headline": "Nike Pegasus", "body": "Guaranteed 50% faster.", "cta": "Buy"}}
    )
    app.dependency_overrides[get_llm_client] = lambda: FakeClient(risky)
    try:
        result = stream_events(client, ids)[-1][1]
    finally:
        app.dependency_overrides.pop(get_llm_client, None)
    risky_check = next(c for c in result["checks"] if c["check_name"] == "risky_claims")
    assert not risky_check["passed"]
    body = "Guaranteed 50% faster."
    assert [body[s["start"] : s["end"]] for s in risky_check["details_json"]["spans"]] == [
        "Guaranteed",
        "50%",
    ]


def test_llm_failure_is_persisted_as_failed_with_error_event(client, ids):
    app.dependency_overrides[get_llm_client] = lambda: FakeClient(
        GOOD_OUTPUT, chunk_size=10, fail_after=2
    )
    try:
        events = stream_events(client, ids)
    finally:
        app.dependency_overrides.pop(get_llm_client, None)

    assert [name for name, _ in events] == ["run", "token", "token", "error"]
    assert events[-1][1]["message"] == "Fake failure"
    with SessionLocal() as db:
        run = db.get(Run, uuid.UUID(events[0][1]["run_id"]))
        assert run.status == "failed"
        assert run.error == "Fake failure"
        assert run.raw_text == GOOD_OUTPUT[:20]  # what streamed before the failure
        assert run.checks == []


@pytest.mark.parametrize("missing", ["brief_id", "prompt_version_id"])
def test_unknown_ids_are_404_before_streaming(client, fake_llm, ids, missing):
    res = client.post("/runs", json={**ids, missing: str(uuid.uuid4())})
    assert res.status_code == 404
    with SessionLocal() as db:
        assert db.scalars(select(Run)).all() == []
    assert fake_llm.calls == []


def test_client_disconnect_marks_run_cancelled(client, ids):
    """Drive the endpoint's generator directly and close it mid-stream, as Starlette
    does when the client goes away."""
    req = load_run_request(RunCreate(**ids))

    async def consume_two_events_then_disconnect():
        gen = create_run(req, FakeClient(GOOD_OUTPUT, chunk_size=10))
        first = await anext(gen)
        await anext(gen)
        await gen.aclose()
        return first

    first = asyncio.run(consume_two_events_then_disconnect())
    with SessionLocal() as db:
        run = db.get(Run, uuid.UUID(first.data["run_id"]))
        assert run.status == "cancelled"
        assert run.raw_text == GOOD_OUTPUT[:10]


def test_get_run_and_list_runs(client, fake_llm, ids):
    run_id = stream_events(client, ids)[0][1]["run_id"]

    fetched = client.get(f"/runs/{run_id}").json()
    assert fetched["status"] == "completed"
    assert len(fetched["checks"]) == 5

    assert [r["id"] for r in client.get(f"/runs?brief_id={ids['brief_id']}").json()] == [run_id]
    assert client.get(f"/runs?brief_id={uuid.uuid4()}").json() == []
    assert client.get(f"/runs/{uuid.uuid4()}").status_code == 404
