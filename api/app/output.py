"""The structure every prompt version must produce, and how raw model text is parsed into it."""

import json
import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class Copy(BaseModel):
    headline: str = Field(min_length=1)
    body: str = Field(min_length=1)
    cta: str = Field(min_length=1)


class Persona(BaseModel):
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)


class CopyOutput(BaseModel):
    # "copy" would shadow BaseModel.copy, so the attribute is copy_ and the JSON key is "copy".
    model_config = ConfigDict(populate_by_name=True)

    copy_: Copy = Field(alias="copy")
    persona: Persona | None = None


def parse_output(raw_text: str) -> tuple[CopyOutput | None, list[str]]:
    """Parse model output into CopyOutput. Returns (output, errors); output is None on failure."""
    text = _FENCE_RE.sub("", raw_text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        return None, [f"Not valid JSON: {e.msg} at line {e.lineno} column {e.colno}"]
    try:
        return CopyOutput.model_validate(data), []
    except ValidationError as e:
        return None, [
            f"{'.'.join(str(p) for p in err['loc']) or '(root)'}: {err['msg']}"
            for err in e.errors()
        ]
