from app.config import get_settings
from app.llm.base import LLMClient, LLMError, StreamEvent, TextDelta, Usage
from app.llm.gemini import GeminiClient

__all__ = ["LLMClient", "LLMError", "StreamEvent", "TextDelta", "Usage", "get_llm_client"]

_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """FastAPI dependency. Tests override it with a FakeClient."""
    global _client
    if _client is None:
        _client = GeminiClient(api_key=get_settings().gemini_api_key or "")
    return _client
