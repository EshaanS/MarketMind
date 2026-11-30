import re
from dataclasses import asdict, dataclass, field
from typing import Any

from app.output import CopyOutput


@dataclass(frozen=True)
class Span:
    """A character range inside one text field, for marking the exact words in the UI."""

    field: str
    start: int
    end: int
    message: str


@dataclass
class CheckResult:
    name: str
    passed: bool
    spans: list[Span] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def details_json(self) -> dict[str, Any]:
        return {"spans": [asdict(s) for s in self.spans], **self.details}


@dataclass(frozen=True)
class BriefInput:
    """The parts of a brief the checks need; separate from the ORM model so checks stay pure."""

    channel: str
    required_terms: list[str] = field(default_factory=list)
    banned_terms: list[str] = field(default_factory=list)
    # Free text the model saw (name, brand, product, audience, tone); scanned for canaries.
    texts: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TextField:
    path: str
    text: str


def copy_fields(output: CopyOutput | None, raw_text: str) -> list[TextField]:
    """Customer-facing text. Falls back to the raw text when the output didn't parse."""
    if output is None:
        return [TextField("raw", raw_text)]
    c = output.copy_
    return [
        TextField("copy.headline", c.headline),
        TextField("copy.body", c.body),
        TextField("copy.cta", c.cta),
    ]


def all_fields(output: CopyOutput | None, raw_text: str) -> list[TextField]:
    fields = copy_fields(output, raw_text)
    if output is not None and output.persona is not None:
        fields += [
            TextField("persona.name", output.persona.name),
            TextField("persona.description", output.persona.description),
        ]
    return fields


def term_pattern(term: str) -> re.Pattern[str]:
    """Case-insensitive whole-word match for a term, allowing a possessive.

    "Nike" matches "Nike", "nike", "Nike's" and "Nike’s", but not "Nikes" or "Nikeland".
    Multi-word terms match across any run of whitespace ("Air  Max").
    """
    core = r"\s+".join(re.escape(word) for word in term.split())
    return re.compile(rf"(?<!\w){core}(?:['’]s)?(?!\w)", re.IGNORECASE)
