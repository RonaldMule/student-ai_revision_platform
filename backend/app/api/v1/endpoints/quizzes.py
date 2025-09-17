import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app import crud, schemas
from app.db import models
from app.api import deps
from app.db.session import get_db
from app.schemas.quiz import (
    Quiz, 
    QuizCreate, 
    QuizUpdate, 
    QuizSummary,
    QuizAttemptCreate,
    QuizAttemptSubmit,
    QuizResult,
    QuizFeedback,
    QuestionType,
    DifficultyLevel
)
from app.services.quiz_generator import quiz_generator

router = APIRouter()

@router.post("/", response_model=Quiz, status_code=status.HTTP_201_CREATED)
async def create_quiz(
    *,
    db: Session = Depends(get_db),
    quiz_in: QuizCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create a new quiz.
    
    This endpoint creates a quiz with the specified parameters and generates questions
    based on the provided content.
    """
    # Create the quiz in the database
    quiz_data = {
        "title": quiz_in.title,
        "description": quiz_in.description,
        "owner_id": current_user.id,
        "is_public": quiz_in.is_public if hasattr(quiz_in, 'is_public') else False,
        "tags": quiz_in.tags,
        "time_limit_minutes": quiz_in.time_limit_minutes,
        "metadata": quiz_in.metadata or {}
    }
    
    quiz = crud.quiz.create(db, obj_in=quiz_data)
    
    # Get content for question generation
    content_objs = []
    for content_id in quiz_in.content_ids:
        content = crud.content.get(db, id=content_id)
        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Content with ID {content_id} not found"
            )
        content_objs.append(content)
    
    # Generate questions in the background
    background_tasks = BackgroundTasks()
    background_tasks.add_task(
        generate_questions_for_quiz,
        db=db,
        quiz_id=quiz.id,
        content_objs=content_objs,
        num_questions=quiz_in.num_questions,
        question_types=quiz_in.question_types,
        difficulty=quiz_in.difficulty,
        tags=quiz_in.tags
    )
    
    # Return the quiz with an empty questions list (questions will be added later)
    quiz_dict = quiz.__dict__.copy()
    quiz_dict["questions"] = []
    return quiz_dict

async def generate_questions_for_quiz(
    db: Session,
    quiz_id: UUID,
    content_objs: List[models.Content],
    num_questions: int,
    question_types: List[QuestionType],
    difficulty: Optional[DifficultyLevel] = None,
    tags: Optional[List[str]] = None
) -> None:
    """Background task to generate questions for a quiz."""
    from app.db.session import SessionLocal
    
    # Use a new database session to avoid issues with the request session
    db = SessionLocal()
    try:
        quiz = crud.quiz.get(db, id=quiz_id)
        if not quiz:
            logger.error(f"Quiz with ID {quiz_id} not found")
            return
            
        # Update quiz status to indicate generation is in progress
        quiz.status = "generating"
        db.commit()
        
        questions_generated = 0
        
        # Distribute questions across content items
        questions_per_content = max(1, num_questions // len(content_objs))
        
        for content in content_objs:
            if questions_generated >= num_questions:
                break
                
            # Get chunks for this content
            chunks = crud.content_chunk.get_by_content_id(db, content_id=content.id)
            if not chunks:
                continue
                
            # Combine chunks into a single text (up to a reasonable length)
            content_text = "\n\n".join(chunk.text for chunk in chunks[:10])  # Limit to first 10 chunks
            
            # Determine how many questions to generate for this content
            num_to_generate = min(
                questions_per_content,
                num_questions - questions_generated
            )
            
            # Generate questions for each requested type
            for q_type in question_types:
                if questions_generated >= num_questions:
                    break
                    
                try:
                    questions = await quiz_generator.generate_questions(
                        content=content_text,
                        question_type=q_type,
                        num_questions=num_to_generate,
                        difficulty=difficulty,
                        tags=tags,
                        metadata={
                            "content_id": str(content.id),
                            "content_title": content.title,
                            "quiz_id": str(quiz_id)
                        }
                    )
                    
                    # Save questions to the database
                    for question in questions:
                        question_data = {
                            "quiz_id": quiz_id,
                            "question_text": question.question_text,
                            "question_type": question.question_type.value,
                            "options": [opt.dict() for opt in question.options] if question.options else None,
                            "correct_answer": question.correct_answer,
                            "explanation": question.explanation,
                            "difficulty": question.difficulty.value,
                            "tags": question.tags,
                            "metadata": question.metadata
                        }
                        crud.quiz_question.create(db, obj_in=question_data)
                        questions_generated += 1
                        
                except Exception as e:
                    logger.error(f"Error generating {q_type} questions: {str(e)}", exc_info=True)
                    continue
        
        # Update quiz status and question count
        quiz.status = "ready"
        quiz.question_count = questions_generated
        db.commit()
        
    except Exception as e:
        logger.error(f"Error in generate_questions_for_quiz: {str(e)}", exc_info=True)
        # Update quiz status to indicate error
        try:
            quiz.status = "error"
            db.commit()
        except:
            pass
    finally:
        db.close()

@router.get("/{quiz_id}", response_model=Quiz)
async def get_quiz(
    *,
    db: Session = Depends(get_db),
    quiz_id: UUID,
    current_user: models.User = Depends(deps.get_current_active_user),
    include_answers: bool = False
) -> Any:
    """
    Get a quiz by ID.
    
    If include_answers is False (default), correct answers and explanations are not included.
    """
    quiz = crud.quiz.get(db, id=quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )
    
    # Check permissions
    if quiz.owner_id != current_user.id and not quiz.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to access this quiz"
        )
    
    # Get questions
    questions = crud.quiz_question.get_by_quiz_id(db, quiz_id=quiz_id)
    
    # Prepare response
    quiz_dict = quiz.__dict__.copy()
    quiz_dict["questions"] = []
    
    for q in questions:
        q_dict = q.__dict__.copy()
        
        # Remove answers if not requested
        if not include_answers:
            q_dict.pop("correct_answer", None)
            q_dict.pop("explanation", None)
            
            # For multiple choice, remove is_correct from options
            if q_dict.get("options"):
                for opt in q_dict["options"]:
                    if isinstance(opt, dict):
                        opt.pop("is_correct", None)
                        opt.pop("explanation", None)
        
        quiz_dict["questions"].append(q_dict)
    
    return quiz_dict

@router.get("/", response_model=List[QuizSummary])
async def list_quizzes(
    *,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve quizzes.
    """
    # Only return quizzes owned by the user or public quizzes
    quizzes = crud.quiz.get_multi_by_owner(
        db, owner_id=current_user.id, skip=skip, limit=limit
    )
    return quizzes

@router.put("/{quiz_id}", response_model=Quiz)
async def update_quiz(
    *,
    db: Session = Depends(get_db),
    quiz_id: UUID,
    quiz_in: QuizUpdate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Update a quiz.
    """
    quiz = crud.quiz.get(db, id=quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )
    
    # Check permissions
    if quiz.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to update this quiz"
        )
    
    return crud.quiz.update(db, db_obj=quiz, obj_in=quiz_in)

@router.delete("/{quiz_id}", response_model=Dict[str, str])
async def delete_quiz(
    *,
    db: Session = Depends(get_db),
    quiz_id: UUID,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Delete a quiz.
    """
    quiz = crud.quiz.get(db, id=quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )
    
    # Check permissions
    if quiz.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to delete this quiz"
        )
    
    crud.quiz.remove(db, id=quiz_id)
    return {"message": "Quiz deleted successfully"}

@router.post("/{quiz_id}/attempts/", response_model=Dict[str, Any])
async def start_quiz_attempt(
    *,
    db: Session = Depends(get_db),
    quiz_id: UUID,
    attempt_in: QuizAttemptCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Start a new quiz attempt.
    """
    # Verify quiz exists and is accessible
    quiz = crud.quiz.get(db, id=quiz_id)
    if not quiz or (quiz.owner_id != current_user.id and not quiz.is_public):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found or not accessible"
        )
    
    # Create a new attempt
    attempt_data = {
        "quiz_id": quiz_id,
        "user_id": current_user.id,
        "started_at": datetime.utcnow(),
        "status": "in_progress"
    }
    
    attempt = crud.quiz_attempt.create(db, obj_in=attempt_data)
    
    # Get the first question (or all questions for the frontend to handle)
    questions = crud.quiz_question.get_by_quiz_id(db, quiz_id=quiz_id)
    
    # Remove correct answers from the response
    for q in questions:
        q.correct_answer = None
        if q.options:
            for opt in q.options:
                opt.is_correct = None
    
    return {
        "attempt_id": attempt.id,
        "quiz": quiz,
        "questions": questions,
        "started_at": attempt.started_at,
        "time_limit_minutes": quiz.time_limit_minutes
    }

@router.post("/attempts/{attempt_id}/submit/", response_model=QuizResult)
async def submit_quiz_attempt(
    *,
    db: Session = Depends(get_db),
    attempt_id: UUID,
    attempt_in: QuizAttemptSubmit,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Submit a quiz attempt and get results.
    """
    # Get the attempt
    attempt = crud.quiz_attempt.get(db, id=attempt_id)
    if not attempt or attempt.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attempt not found or not accessible"
        )
    
    # Verify the attempt is still in progress
    if attempt.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This attempt has already been submitted"
        )
    
    # Get the quiz and questions
    quiz = crud.quiz.get(db, id=attempt.quiz_id)
    questions = crud.quiz_question.get_by_quiz_id(db, quiz_id=quiz.id)
    
    # Grade the attempt
    correct_count = 0
    total_questions = len(questions)
    details = []
    
    # Create a map of question_id to question for faster lookup
    question_map = {str(q.id): q for q in questions}
    
    # Grade each answer
    for answer in attempt_in.answers:
        question = question_map.get(str(answer.question_id))
        if not question:
            continue
            
        is_correct = False
        
        # Grade based on question type
        if question.question_type == "multiple_choice":
            is_correct = answer.answer == question.correct_answer
        elif question.question_type == "true_false":
            is_correct = bool(answer.answer) == bool(question.correct_answer)
        elif question.question_type in ["short_answer", "fill_in_the_blank"]:
            # For short answer, we might want to do more sophisticated matching
            # For now, just do a simple case-insensitive comparison
            correct_answer = str(question.correct_answer or "").lower().strip()
            user_answer = str(answer.answer or "").lower().strip()
            is_correct = user_answer == correct_answer
        
        if is_correct:
            correct_count += 1
        
        # Add to details
        details.append({
            "question_id": str(question.id),
            "question_text": question.question_text,
            "user_answer": answer.answer,
            "correct_answer": question.correct_answer,
            "is_correct": is_correct,
            "explanation": question.explanation
        })
    
    # Calculate score
    score = (correct_count / total_questions) * 100 if total_questions > 0 else 0
    
    # Update the attempt
    attempt_update = {
        "completed_at": attempt_in.completed_at,
        "score": score,
        "status": "completed",
        "details": {
            "correct_answers": correct_count,
            "total_questions": total_questions,
            "questions": details
        }
    }
    
    updated_attempt = crud.quiz_attempt.update(db, db_obj=attempt, obj_in=attempt_update)
    
    # Return the result
    return QuizResult(
        attempt_id=attempt_id,
        quiz_id=quiz.id,
        user_id=current_user.id,
        score=score,
        correct_answers=correct_count,
        total_questions=total_questions,
        time_taken_seconds=(updated_attempt.completed_at - attempt.started_at).total_seconds(),
        started_at=attempt.started_at,
        completed_at=updated_attempt.completed_at,
        details=details
    )

@router.post("/questions/{question_id}/feedback/", status_code=status.HTTP_201_CREATED)
async def submit_question_feedback(
    *,
    db: Session = Depends(get_db),
    question_id: UUID,
    feedback: QuizFeedback,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Dict[str, str]:
    """
    Submit feedback for a quiz question.
    """
    # Verify the question exists
    question = crud.quiz_question.get(db, id=question_id)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found"
        )
    
    # Create feedback record
    feedback_data = {
        "question_id": question_id,
        "user_id": current_user.id,
        "rating": feedback.rating,
        "feedback": feedback.feedback,
        "is_flagged": feedback.is_flagged,
        "metadata": {
            "quiz_id": str(question.quiz_id)
        }
    }
    
    crud.quiz_feedback.create(db, obj_in=feedback_data)
    
    return {"message": "Feedback submitted successfully"}

@router.get("/topics/suggestions/", response_model=List[Dict[str, Any]])
async def get_quiz_topic_suggestions(
    *,
    db: Session = Depends(get_db),
    query: Optional[str] = None,
    subject_id: Optional[UUID] = None,
    limit: int = 10,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get topic suggestions for quiz generation.
    """
    # Get topics that the user has content for
    topics = crud.topic.get_user_topics_with_content(
        db, 
        user_id=current_user.id,
        query=query,
        subject_id=subject_id,
        limit=limit
    )
    
    return [
        {
            "id": topic.id,
            "name": topic.name,
            "subject_id": topic.subject_id,
            "subject_name": getattr(topic.subject, "name", None),
            "content_count": getattr(topic, "content_count", 0)
        }
        for topic in topics
    ]
