import asyncio
from collections.abc import AsyncIterator

from app.llm.base import LLMError, StreamEvent, TextDelta, Usage

DEFAULT_USAGE = Usage(tokens_in=120, tokens_out=60)


class FakeClient:
    """Replays a fixed response in small chunks. Used by tests; no network.

    fail_after: raise LLMError after this many chunks (0 = before any text).
    """

    def __init__(
        self,
        text: str,
        *,
        chunk_size: int = 8,
        usage: Usage | None = DEFAULT_USAGE,
        fail_after: int | None = None,
        delay: float = 0.0,
    ) -> None:
        self.text = text
        self.chunk_size = chunk_size
        self.usage = usage
        self.fail_after = fail_after
        self.delay = delay
        self.calls: list[dict] = []

    async def stream(
        self, prompt: str, *, model: str, temperature: float
    ) -> AsyncIterator[StreamEvent]:
        self.calls.append({"prompt": prompt, "model": model, "temperature": temperature})
        chunks = [
            self.text[i : i + self.chunk_size] for i in range(0, len(self.text), self.chunk_size)
        ]
        for n, chunk in enumerate(chunks):
            if self.fail_after is not None and n >= self.fail_after:
                raise LLMError("Fake failure")
            if self.delay:
                await asyncio.sleep(self.delay)
            yield TextDelta(chunk)
        if self.fail_after is not None and self.fail_after >= len(chunks):
            raise LLMError("Fake failure")
        if self.usage is not None:
            yield self.usage
