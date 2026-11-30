import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import PromptVersion
from app.prompts import PLACEHOLDERS
from app.schemas import PromptVersionCreate, PromptVersionOut

router = APIRouter(prefix="/prompt-versions", tags=["prompt versions"])
DB = Annotated[Session, Depends(get_db)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_prompt_version(body: PromptVersionCreate, db: DB) -> PromptVersionOut:
    version = PromptVersion(**body.model_dump())
    db.add(version)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, f'A prompt version named "{body.name}" already exists'
        ) from None
    db.refresh(version)
    return PromptVersionOut.model_validate(version)


@router.get("")
def list_prompt_versions(db: DB) -> list[PromptVersionOut]:
    query = select(PromptVersion).order_by(PromptVersion.created_at.desc())
    return [PromptVersionOut.model_validate(v) for v in db.scalars(query)]


@router.get("/placeholders")
def list_placeholders() -> dict[str, str]:
    """The $placeholders a template may use, with what each is replaced by."""
    return PLACEHOLDERS


@router.get("/{version_id}")
def get_prompt_version(version_id: uuid.UUID, db: DB) -> PromptVersionOut:
    version = db.get(PromptVersion, version_id)
    if version is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Prompt version not found")
    return PromptVersionOut.model_validate(version)
