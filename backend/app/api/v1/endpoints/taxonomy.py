from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.schemas import taxonomy as taxonomy_schema
from app.db.models.taxonomy import Subject, Topic
from app.api import deps

router = APIRouter()

@router.get("/subjects/", response_model=List[taxonomy_schema.Subject])
def read_subjects(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
) -> List[Subject]:
    """
    Retrieve subjects.
    """
    subjects = crud.subject.get_multi(db, skip=skip, limit=limit)
    return subjects

@router.get("/topics/", response_model=List[taxonomy_schema.Topic])
def read_topics(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    subject_id: Optional[str] = None,
) -> List[Topic]:
    """
    Retrieve topics, optionally filtered by subject.
    """
    if subject_id:
        subject = crud.subject.get(db, id=subject_id)
        if not subject:
            raise HTTPException(status_code=404, detail="Subject not found")
        topics = crud.topic.get_multi_by_subject(db, subject_id=subject_id, skip=skip, limit=limit)
    else:
        topics = crud.topic.get_multi(db, skip=skip, limit=limit)
    return topics
