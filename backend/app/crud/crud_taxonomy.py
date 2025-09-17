from sqlalchemy.orm import Session

from typing import List
from uuid import UUID

from app.crud.base import CRUDBase
from app.db.models.taxonomy import Subject, Topic
from app.schemas.taxonomy import SubjectCreate, SubjectUpdate, TopicCreate, TopicUpdate


class CRUDSubject(CRUDBase[Subject, SubjectCreate, SubjectUpdate]):
    pass


class CRUDTopic(CRUDBase[Topic, TopicCreate, TopicUpdate]):
    def create_with_subject(self, db: Session, *, obj_in: TopicCreate) -> Topic:
        # This logic can be expanded to ensure the subject exists, etc.
        return super().create(db, obj_in=obj_in)

    def get_multi_by_subject(
        self, db: Session, *, subject_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[Topic]:
        return (
            db.query(self.model)
            .filter(Topic.subject_id == subject_id)
            .offset(skip)
            .limit(limit)
            .all()
        )


subject = CRUDSubject(Subject)
topic = CRUDTopic(Topic)
