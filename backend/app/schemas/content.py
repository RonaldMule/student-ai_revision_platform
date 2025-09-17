from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, HttpUrl
from uuid import UUID, uuid4

class ContentType(str, Enum):
    PDF = "pdf"
    TEXT = "text"
    MARKDOWN = "markdown"
    URL = "url"

class ContentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"

class ContentBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255, description="Title of the content")
    description: Optional[str] = Field(None, max_length=2000, description="Optional description of the content")
    content_type: ContentType = Field(..., description="Type of the content")
    subject_id: Optional[UUID] = Field(None, description="ID of the subject this content belongs to")
    topic_ids: List[UUID] = Field(default_factory=list, description="List of topic IDs this content is related to")
    is_public: bool = Field(False, description="Whether the content is publicly accessible")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata for the content")

class ContentCreate(ContentBase):
    pass

class ContentUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    subject_id: Optional[UUID] = None
    topic_ids: Optional[List[UUID]] = None
    is_public: Optional[bool] = None
    metadata: Optional[Dict[str, Any]] = None

class ContentInDBBase(ContentBase):
    id: UUID = Field(default_factory=uuid4, description="Unique identifier for the content")
    owner_id: UUID = Field(..., description="ID of the user who uploaded the content")
    status: ContentStatus = Field(ContentStatus.UPLOADED, description="Processing status of the content")
    file_path: Optional[str] = Field(None, description="Path to the stored file, if applicable")
    file_size: Optional[int] = Field(None, description="Size of the file in bytes, if applicable")
    mime_type: Optional[str] = Field(None, description="MIME type of the file, if applicable")
    page_count: Optional[int] = Field(None, description="Number of pages, if applicable")
    word_count: Optional[int] = Field(None, description="Word count, if applicable")
    processed_text: Optional[str] = Field(None, description="Extracted/processed text content")
    thumbnail_url: Optional[HttpUrl] = Field(None, description="URL to the thumbnail image, if applicable")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="When the content was created")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="When the content was last updated")
    processed_at: Optional[datetime] = Field(None, description="When the content was processed")
    error_message: Optional[str] = Field(None, description="Error message if processing failed")

    class Config:
        orm_mode = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

class Content(ContentInDBBase):
    """Content schema for API responses."""
    pass

class ContentInDB(ContentInDBBase):
    """Content schema for database operations."""
    pass

# Schemas for file uploads
class FileUploadResponse(BaseModel):
    """Response schema for file uploads."""
    content_id: UUID
    filename: str
    content_type: str
    size: int
    status: str
    message: Optional[str] = None

class ContentProcessingResult(BaseModel):
    """Schema for content processing results."""
    content_id: UUID
    status: ContentStatus
    page_count: Optional[int] = None
    word_count: Optional[int] = None
    duration_seconds: Optional[float] = None
    error: Optional[str] = None

# Schemas for content chunks
class ContentChunk(BaseModel):
    """A chunk of processed content."""
    id: UUID = Field(default_factory=uuid4)
    content_id: UUID
    chunk_index: int
    text: str
    page_number: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = Field(None, description="Vector embedding of the chunk")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        orm_mode = True
