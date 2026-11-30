from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class Usage:
    tokens_in: int
    # Includes thinking tokens, which are billed as output.
    tokens_out: int


StreamEvent = TextDelta | Usage


class LLMError(Exception):
    """A generation failed. The message is safe to store and show (no secrets)."""


class LLMClient(Protocol):
    def stream(self, prompt: str, *, model: str, temperature: float) -> AsyncIterator[StreamEvent]:
        """Yield TextDelta chunks as they arrive, then one Usage at the end if known.

        Raises LLMError on failure.
        """
        ...
