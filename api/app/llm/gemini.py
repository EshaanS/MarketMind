from collections.abc import AsyncIterator

from google import genai
from google.genai import errors, types

from app.llm.base import LLMError, StreamEvent, TextDelta, Usage


class GeminiClient:
    """Streams from the Gemini API. The SDK sends the key in a header, never the URL."""

    def __init__(self, api_key: str) -> None:
        self._client = genai.Client(api_key=api_key)

    async def stream(
        self, prompt: str, *, model: str, temperature: float
    ) -> AsyncIterator[StreamEvent]:
        config = types.GenerateContentConfig(
            temperature=temperature,
            response_mime_type="application/json",
        )
        usage = None
        try:
            chunks = await self._client.aio.models.generate_content_stream(
                model=model, contents=prompt, config=config
            )
            async for chunk in chunks:
                if chunk.text:
                    yield TextDelta(chunk.text)
                if chunk.usage_metadata is not None:
                    usage = chunk.usage_metadata
        except errors.APIError as e:
            raise LLMError(f"Gemini {e.code} {e.status}: {e.message}") from e
        if usage is not None:
            yield Usage(
                tokens_in=usage.prompt_token_count or 0,
                tokens_out=(usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
            )
