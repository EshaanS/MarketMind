import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Brief
from app.schemas import BriefCreate, BriefOut

router = APIRouter(prefix="/briefs", tags=["briefs"])
DB = Annotated[Session, Depends(get_db)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_brief(body: BriefCreate, db: DB) -> BriefOut:
    brief = Brief(**body.model_dump())
    db.add(brief)
    db.commit()
    db.refresh(brief)
    return BriefOut.model_validate(brief)


@router.get("")
def list_briefs(db: DB, golden: bool | None = None) -> list[BriefOut]:
    query = select(Brief).order_by(Brief.created_at.desc())
    if golden is not None:
        query = query.where(Brief.is_golden == golden)
    return [BriefOut.model_validate(b) for b in db.scalars(query)]


@router.get("/{brief_id}")
def get_brief(brief_id: uuid.UUID, db: DB) -> BriefOut:
    brief = db.get(Brief, brief_id)
    if brief is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Brief not found")
    return BriefOut.model_validate(brief)
