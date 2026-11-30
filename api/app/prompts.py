"""Prompt templates use string.Template ($name) placeholders, so JSON examples with braces
can appear in a template without escaping."""

import json
from string import Template

from app.checks.length import CHANNEL_LIMITS
from app.models import Brief

PLACEHOLDERS: dict[str, str] = {
    "brand": "Brand name",
    "product": "Product description",
    "audience": "Target audience",
    "tone": "Tone of voice",
    "channel": "ad, email or social",
    "required_terms": "Comma-separated required terms, or 'none'",
    "banned_terms": "Comma-separated banned terms, or 'none'",
    "limits": "Character limits for the channel, e.g. 'headline <= 40, body <= 125, cta <= 20'",
    "brief_json": "The whole brief as a JSON object, for prompts that fence it off as data",
}


def template_errors(template: str) -> list[str]:
    t = Template(template)
    if not t.is_valid():
        return ["Invalid placeholder syntax. Use $name or ${name}; write $$ for a literal $."]
    unknown = sorted(set(t.get_identifiers()) - PLACEHOLDERS.keys())
    return [f"Unknown placeholder ${name}" for name in unknown]


def _terms(terms: list[str]) -> str:
    return ", ".join(terms) if terms else "none"


def render_prompt(template: str, brief: Brief) -> str:
    limits = CHANNEL_LIMITS[brief.channel]
    values = {
        "brand": brief.brand,
        "product": brief.product,
        "audience": brief.audience,
        "tone": brief.tone,
        "channel": brief.channel,
        "required_terms": _terms(brief.required_terms),
        "banned_terms": _terms(brief.banned_terms),
        "limits": ", ".join(f"{field} <= {n}" for field, n in limits.items()),
        "brief_json": json.dumps(
            {
                "brand": brief.brand,
                "product": brief.product,
                "audience": brief.audience,
                "tone": brief.tone,
                "channel": brief.channel,
            },
            indent=2,
            ensure_ascii=False,
        ),
    }
    return Template(template).substitute(values)
