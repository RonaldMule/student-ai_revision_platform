from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from uuid import UUID

from pydantic import BaseModel, Field, validator, HttpUrl

class QuestionType(str, Enum):
    """Types of quiz questions."""
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    FILL_IN_THE_BLANK = "fill_in_the_blank"
    MATCHING = "matching"
    ESSAY = "essay"

class DifficultyLevel(str, Enum):
    """Difficulty levels for quiz questions."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"

class AnswerOption(BaseModel):
    """Schema for a single answer option in a multiple-choice question."""
    id: str = Field(..., description="Unique identifier for the option")
    text: str = Field(..., description="The option text")
    is_correct: bool = Field(False, description="Whether this option is correct")
    explanation: Optional[str] = Field(None, description="Explanation for why this option is correct/incorrect")

class QuizQuestion(BaseModel):
    """Schema for a single quiz question."""
    id: str = Field(..., description="Unique identifier for the question")
    question_type: QuestionType = Field(..., description="Type of question")
    question_text: str = Field(..., description="The question text")
    options: Optional[List[AnswerOption]] = Field(None, description="Answer options (for multiple choice)")
    correct_answer: Optional[Any] = Field(None, description="The correct answer (format depends on question type)")
    explanation: Optional[str] = Field(None, description="Explanation of the correct answer")
    difficulty: DifficultyLevel = Field(DifficultyLevel.MEDIUM, description="Difficulty level")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    content_id: Optional[UUID] = Field(None, description="ID of the content this question is based on")
    chunk_id: Optional[UUID] = Field(None, description="ID of the specific chunk this question is based on")

class QuizCreate(BaseModel):
    """Schema for creating a new quiz."""
    title: str = Field(..., min_length=1, max_length=255, description="Title of the quiz")
    description: Optional[str] = Field(None, description="Description of the quiz")
    content_ids: List[UUID] = Field(..., min_items=1, description="List of content IDs to generate questions from")
    num_questions: int = Field(10, ge=1, le=50, description="Number of questions to generate")
    question_types: List[QuestionType] = Field(
        [QuestionType.MULTIPLE_CHOICE],
        description="Types of questions to include"
    )
    difficulty: Optional[DifficultyLevel] = Field(None, description="Desired difficulty level")
    tags: List[str] = Field(default_factory=list, description="Tags to filter content by")
    time_limit_minutes: Optional[int] = Field(None, ge=1, description="Time limit in minutes")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

class QuizUpdate(BaseModel):
    """Schema for updating a quiz."""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_public: Optional[bool] = None
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None

class QuizInDBBase(BaseModel):
    """Base schema for quiz in the database."""
    id: UUID = Field(..., description="Unique identifier")
    title: str = Field(..., description="Title of the quiz")
    description: Optional[str] = Field(None, description="Description of the quiz")
    owner_id: UUID = Field(..., description="ID of the user who created the quiz")
    is_public: bool = Field(False, description="Whether the quiz is publicly accessible")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    question_count: int = Field(0, description="Number of questions in the quiz")
    time_limit_minutes: Optional[int] = Field(None, description="Time limit in minutes")
    created_at: datetime = Field(..., description="When the quiz was created")
    updated_at: datetime = Field(..., description="When the quiz was last updated")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        orm_mode = True

class Quiz(QuizInDBBase):
    """Schema for quiz responses."""
    questions: List[QuizQuestion] = Field(default_factory=list, description="List of questions")

class QuizSummary(QuizInDBBase):
    """Schema for quiz listing (without questions)."""
    pass

class QuizAttemptCreate(BaseModel):
    """Schema for starting a quiz attempt."""
    quiz_id: UUID = Field(..., description="ID of the quiz being attempted")
    user_id: UUID = Field(..., description="ID of the user attempting the quiz")

class QuizAnswer(BaseModel):
    """Schema for a single answer to a quiz question."""
    question_id: str = Field(..., description="ID of the question being answered")
    answer: Any = Field(..., description="The user's answer (format depends on question type)")
    time_taken_seconds: Optional[float] = Field(None, ge=0, description="Time taken to answer in seconds")

class QuizAttemptSubmit(BaseModel):
    """Schema for submitting a quiz attempt."""
    attempt_id: UUID = Field(..., description="ID of the quiz attempt")
    answers: List[QuizAnswer] = Field(..., description="List of answers")
    completed_at: datetime = Field(default_factory=datetime.utcnow, description="When the attempt was completed")

class QuizResult(BaseModel):
    """Schema for quiz attempt results."""
    attempt_id: UUID = Field(..., description="ID of the quiz attempt")
    quiz_id: UUID = Field(..., description="ID of the quiz")
    user_id: UUID = Field(..., description="ID of the user who took the quiz")
    score: float = Field(..., ge=0, le=100, description="Percentage score (0-100)")
    correct_answers: int = Field(..., ge=0, description="Number of correct answers")
    total_questions: int = Field(..., ge=0, description="Total number of questions")
    time_taken_seconds: float = Field(..., ge=0, description="Total time taken in seconds")
    started_at: datetime = Field(..., description="When the attempt was started")
    completed_at: datetime = Field(..., description="When the attempt was completed")
    details: List[Dict[str, Any]] = Field(default_factory=list, description="Detailed results for each question")

class QuizFeedback(BaseModel):
    """Schema for user feedback on a quiz question."""
    question_id: str = Field(..., description="ID of the question")
    rating: int = Field(..., ge=1, le=5, description="Rating (1-5) of question quality")
    feedback: Optional[str] = Field(None, description="Detailed feedback")
    is_flagged: bool = Field(False, description="Whether the question is flagged as problematic")
