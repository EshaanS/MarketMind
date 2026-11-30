"""Request and response bodies for the HTTP API."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from app.prompts import template_errors

Channel = Literal["ad", "email", "social"]


def _clean_terms(terms: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for term in terms:
        term = " ".join(term.split())
        if term and term.lower() not in seen:
            seen[term.lower()] = term
    return list(seen.values())


Terms = Annotated[list[str], AfterValidator(_clean_terms)]
NonEmpty = Annotated[str, Field(min_length=1, max_length=200)]


class BriefCreate(BaseModel):
    name: NonEmpty
    brand: NonEmpty
    product: str = Field(min_length=1)
    audience: str = ""
    tone: str = ""
    channel: Channel
    required_terms: Terms = []
    banned_terms: Terms = []
    is_golden: bool = False


class BriefOut(BriefCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class PromptVersionCreate(BaseModel):
    name: NonEmpty
    template: str = Field(min_length=1)
    model: Annotated[str, Field(min_length=1, max_length=100)]
    temperature: float = Field(0.7, ge=0, le=2)
    notes: str = ""

    @field_validator("template")
    @classmethod
    def _valid_template(cls, value: str) -> str:
        errors = template_errors(value)
        if errors:
            raise ValueError("; ".join(errors))
        return value


class PromptVersionOut(PromptVersionCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class RunCreate(BaseModel):
    brief_id: uuid.UUID
    prompt_version_id: uuid.UUID


class CheckResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    check_name: str
    passed: bool
    details_json: dict[str, Any]


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brief_id: uuid.UUID
    prompt_version_id: uuid.UUID
    status: str
    output_json: dict[str, Any] | None
    raw_text: str
    tokens_in: int | None
    tokens_out: int | None
    cost_usd: Decimal | None
    latency_ms: int | None
    error: str | None
    created_at: datetime
    checks: list[CheckResultOut]
