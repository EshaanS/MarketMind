import asyncio
from decimal import Decimal

import pytest

from app.llm import LLMError, TextDelta, Usage
from app.llm.fake import FakeClient
from app.llm.pricing import cost_usd


def collect(client: FakeClient) -> list:
    async def run():
        return [e async for e in client.stream("p", model="m", temperature=0.1)]

    return asyncio.run(run())


def test_cost_uses_per_million_prices_and_ignores_models_prefix():
    assert cost_usd("gemini-2.5-flash-lite", 1_000_000, 1_000_000) == Decimal("0.50")
    assert cost_usd("models/gemini-2.5-flash-lite", 1000, 500) == Decimal("0.0003")


def test_cost_is_none_for_unknown_model_or_missing_usage():
    assert cost_usd("some-new-model", 10, 10) is None
    assert cost_usd("gemini-2.5-flash", None, 10) is None


def test_fake_client_streams_text_then_usage():
    events = collect(FakeClient("hello world", chunk_size=4))
    deltas = [e.text for e in events if isinstance(e, TextDelta)]
    assert deltas == ["hell", "o wo", "rld"]
    assert isinstance(events[-1], Usage)


def test_fake_client_can_fail_mid_stream():
    client = FakeClient("hello world", chunk_size=4, fail_after=2)
    with pytest.raises(LLMError):
        collect(client)
