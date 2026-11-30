"""Request payloads shared by API tests."""

BRIEF = {
    "name": "Pegasus launch",
    "brand": "Nike",
    "product": "Pegasus 41 road running shoe",
    "audience": "Weekend runners training for a first half marathon",
    "tone": "Encouraging, plain-spoken",
    "channel": "ad",
    "required_terms": ["Nike", "Pegasus"],
    "banned_terms": ["cheap"],
}

PROMPT_VERSION = {
    "name": "test-v1",
    "template": (
        "Write $channel copy for $brand: $product. Audience: $audience. Tone: $tone.\n"
        "Must mention: $required_terms. Never say: $banned_terms. Limits: $limits.\n"
        'Reply as JSON: {"copy": {"headline": "", "body": "", "cta": ""}}'
    ),
    "model": "fake-model",
    "temperature": 0.5,
}


def brief(**overrides) -> dict:
    return {**BRIEF, **overrides}


def prompt_version(**overrides) -> dict:
    return {**PROMPT_VERSION, **overrides}
