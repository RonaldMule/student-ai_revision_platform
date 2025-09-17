import uuid
from sqlalchemy import Column, String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.db.mixins import TimestampMixin
from app.db.models.content import content_topics

class Subject(Base, TimestampMixin):
    __tablename__ = "subject"
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    
    # Relationships
    topics = relationship("Topic", back_populates="subject", cascade="all, delete-orphan")
    contents = relationship("Content", back_populates="subject")

class Topic(Base, TimestampMixin):
    __tablename__ = "topic"
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Relationships
    subject_id = Column(PG_UUID(as_uuid=True), ForeignKey("subject.id"), nullable=False)
    subject = relationship("Subject", back_populates="topics")
    contents = relationship("Content", secondary=content_topics, back_populates="topics")
