import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db import models
from app import schemas
from app.core.security import get_password_hash
from app.crud.base import CRUDBase
from app.schemas.content import ContentStatus, ContentType

logger = logging.getLogger(__name__)

class CRUDContent(CRUDBase[models.Content, schemas.ContentCreate, schemas.ContentUpdate]):
    """CRUD operations for Content model."""
    
    def get_multi_by_owner(
        self, db: Session, *, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> List[models.Content]:
        """Get multiple content items by owner ID."""
        return (
            db.query(self.model)
            .filter(models.Content.owner_id == owner_id)
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def get_by_title(
        self, db: Session, *, title: str, owner_id: uuid.UUID
    ) -> Optional[models.Content]:
        """Get content by title and owner ID."""
        return (
            db.query(self.model)
            .filter(
                models.Content.title == title,
                models.Content.owner_id == owner_id,
            )
            .first()
        )
    
    def create_with_owner(
        self, db: Session, *, obj_in: schemas.ContentCreate, owner_id: uuid.UUID
    ) -> models.Content:
        """Create new content with owner."""
        # Check if content with same title already exists for this user
        if self.get_by_title(db, title=obj_in.title, owner_id=owner_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Content with this title already exists",
            )
        
        # Convert Pydantic model to dict and add owner_id
        db_obj_data = obj_in.dict(exclude_unset=True)
        db_obj_data["owner_id"] = owner_id
        
        # Create the content
        return super().create(db, obj_in=db_obj_data)
    
    def update_status(
        self,
        db: Session,
        *,
        db_obj: models.Content,
        status: ContentStatus,
        error_message: Optional[str] = None,
    ) -> models.Content:
        """Update content status and related timestamps."""
        update_data = {"status": status}
        
        if status == ContentStatus.PROCESSED:
            update_data["processed_at"] = datetime.utcnow()
        
        if error_message:
            update_data["error_message"] = error_message
        
        return self.update(db, db_obj=db_obj, obj_in=update_data)
    
    def add_chunk(
        self,
        db: Session,
        *,
        content_id: uuid.UUID,
        chunk_data: Dict[str, Any],
    ) -> models.ContentChunk:
        """Add a chunk to content."""
        # Create the chunk
        chunk = models.ContentChunk(
            content_id=content_id,
            **chunk_data,
        )
        db.add(chunk)
        db.commit()
        db.refresh(chunk)
        return chunk
    
    def get_chunks(
        self,
        db: Session,
        *,
        content_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> List[models.ContentChunk]:
        """Get chunks for a content item."""
        return (
            db.query(models.ContentChunk)
            .filter(models.ContentChunk.content_id == content_id)
            .order_by(models.ContentChunk.chunk_index)
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def search(
        self,
        db: Session,
        *,
        query: str,
        owner_id: Optional[uuid.UUID] = None,
        content_types: Optional[List[ContentType]] = None,
        subject_id: Optional[uuid.UUID] = None,
        topic_ids: Optional[List[uuid.UUID]] = None,
        is_public: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[models.Content]:
        """Search content with filters."""
        from sqlalchemy import or_
        
        # Start building the query
        q = db.query(self.model)
        
        # Apply text search
        if query:
            q = q.filter(
                or_(
                    models.Content.title.ilike(f"%{query}%"),
                    models.Content.description.ilike(f"%{query}%"),
                    models.Content.processed_text.ilike(f"%{query}%")
                )
            )
        
        # Apply filters
        if owner_id:
            q = q.filter(models.Content.owner_id == owner_id)
        
        if content_types:
            q = q.filter(models.Content.content_type.in_(content_types))
        
        if subject_id:
            q = q.filter(models.Content.subject_id == subject_id)
        
        if topic_ids:
            q = q.join(
                models.content_topics,
                models.Content.id == models.content_topics.c.content_id
            ).filter(models.content_topics.c.topic_id.in_(topic_ids))
        
        if is_public is not None:
            q = q.filter(models.Content.is_public == is_public)
        
        # Apply pagination
        return q.offset(skip).limit(limit).all()

# Create a singleton instance
content = CRUDContent(models.Content)
