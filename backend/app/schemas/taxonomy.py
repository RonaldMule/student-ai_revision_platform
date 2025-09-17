from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

# --- Subject Schemas ---
class SubjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Name of the subject")
    description: Optional[str] = Field(None, max_length=2000, description="Optional description of the subject")

class SubjectCreate(SubjectBase):
    pass

class SubjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)

class SubjectInDBBase(SubjectBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class Subject(SubjectInDBBase):
    pass

# --- Topic Schemas ---
class TopicBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Name of the topic")
    description: Optional[str] = Field(None, max_length=2000, description="Optional description of the topic")
    subject_id: UUID = Field(..., description="The subject this topic belongs to")

class TopicCreate(TopicBase):
    pass

class TopicUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)

class TopicInDBBase(TopicBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class Topic(TopicInDBBase):
    pass

# For showing relationships in other schemas
class TopicInSubject(BaseModel):
    id: UUID
    name: str

    class Config:
        orm_mode = True

class SubjectWithTopics(Subject):
    topics: List[TopicInSubject] = []
