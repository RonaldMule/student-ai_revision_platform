import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Table,
    UniqueConstraint,
    event,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.db.mixins import TimestampMixin

# Association table for many-to-many relationship between content and topics
content_topics = Table(
    "content_topics",
    Base.metadata,
    Column("content_id", PG_UUID(as_uuid=True), ForeignKey("content.id"), primary_key=True),
    Column("topic_id", PG_UUID(as_uuid=True), ForeignKey("topic.id"), primary_key=True),
)

class ContentStatus(str, PyEnum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"

class ContentType(str, PyEnum):
    PDF = "pdf"
    TEXT = "text"
    MARKDOWN = "markdown"
    URL = "url"

class Content(Base, TimestampMixin):
    """Content model for storing uploaded study materials."""
    __tablename__ = "content"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    content_type = Column(Enum(ContentType), nullable=False)
    status = Column(Enum(ContentStatus), default=ContentStatus.UPLOADED, nullable=False)
    
    # File storage information
    file_path = Column(String(512), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_size = Column(Integer, nullable=True)  # in bytes
    mime_type = Column(String(100), nullable=True)
    
    # Content analysis
    page_count = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    processed_text = Column(Text, nullable=True)
    thumbnail_path = Column(String(512), nullable=True)
    
    # Metadata
    is_public = Column(Boolean, default=False, nullable=False)
    meta_data = Column(JSON, default=dict, nullable=False)
    
    # Timestamps
    processed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Relationships
    owner_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    subject_id = Column(PG_UUID(as_uuid=True), ForeignKey("subject.id"), nullable=True)
    
    creator = relationship("User", back_populates="created_content")
    subject = relationship("Subject", back_populates="contents")
    topics = relationship("Topic", secondary=content_topics, back_populates="contents")
    chunks = relationship("ContentChunk", back_populates="content", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Content {self.title} ({self.content_type})>"

class ContentChunk(Base, TimestampMixin):
    """Chunks of processed content for vector search and processing."""
    __tablename__ = "content_chunks"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id = Column(PG_UUID(as_uuid=True), ForeignKey("content.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=True)
    text = Column(Text, nullable=False)
    meta_data = Column(JSON, default=dict, nullable=False)
    embedding = Column(JSON, nullable=True)  # Storing vector embeddings as JSON array
    
    # Relationships
    content = relationship("Content", back_populates="chunks")
    
    # Indexes
    __table_args__ = (
        UniqueConstraint('content_id', 'chunk_index', name='_content_chunk_uc'),
    )
    
    def __repr__(self) -> str:
        return f"<ContentChunk {self.id} of content {self.content_id}>"


