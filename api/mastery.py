"""
Mastery Tracking API Endpoints
Implements the core mastery tracking functionality as outlined in developer requirements
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import logging
from core.database import get_db_connection, release_db_connection

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic Models
class Topic(BaseModel):
    id: int
    name: str
    subject: str
    class_level: str
    description: Optional[str] = None
    prerequisites_jsonb: List[int] = []
    difficulty: int = Field(ge=1, le=10)
    estimated_time_to_mastery: int
    created_at: datetime
    updated_at: datetime

class StudentTopicProgress(BaseModel):
    id: int
    student_id: int
    topic_id: int
    status: str  # NOT_STARTED, IN_PROGRESS, STRUGGLING, MASTERED
    current_score_avg: float
    attempts_count: int
    last_attempt_at: Optional[datetime] = None
    mastery_achieved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class QuizAttempt(BaseModel):
    student_id: int
    topic_id: int
    quiz_type: str = "practice"
    questions_total: int
    questions_correct: int
    score_percentage: float
    time_spent_minutes: Optional[int] = None
    metadata: Dict[str, Any] = {}

class LearningRecommendation(BaseModel):
    topic_id: int
    topic_name: str
    subject: str
    difficulty: int
    reason: str
    priority: int

class StudentLearningPath(BaseModel):
    student_id: int
    total_topics: int
    mastered_topics: int
    struggling_topics: int
    in_progress_topics: int
    mastery_percentage: float
    recommendations: List[LearningRecommendation]

# API Endpoints

@router.get("/topics", response_model=List[Topic])
async def get_topics(
    subject: Optional[str] = Query(None, description="Filter by subject"),
    class_level: Optional[str] = Query(None, description="Filter by class level"),
    difficulty_min: Optional[int] = Query(None, ge=1, le=10),
    difficulty_max: Optional[int] = Query(None, ge=1, le=10)
):
    """Get all topics with optional filtering"""
    conn = None
    try:
        conn = get_db_connection()
        
        # Build dynamic query
        where_conditions = []
        params = []
        
        if subject:
            where_conditions.append("subject = %s")
            params.append(subject)
        
        if class_level:
            where_conditions.append("class_level = %s")
            params.append(class_level)
            
        if difficulty_min:
            where_conditions.append("difficulty >= %s")
            params.append(difficulty_min)
            
        if difficulty_max:
            where_conditions.append("difficulty <= %s")
            params.append(difficulty_max)
        
        where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""
        
        query = f"""
            SELECT id, name, subject, class_level, description, prerequisites_jsonb, 
                   difficulty, estimated_time_to_mastery, created_at, updated_at
            FROM topics{where_clause}
            ORDER BY subject, difficulty, name
        """
        
        with conn.cursor() as cur:
            cur.execute(query, params)
            topics = cur.fetchall()
            
        return [
            Topic(
                id=topic[0],
                name=topic[1],
                subject=topic[2],
                class_level=topic[3],
                description=topic[4],
                prerequisites_jsonb=topic[5] or [],
                difficulty=topic[6],
                estimated_time_to_mastery=topic[7],
                created_at=topic[8],
                updated_at=topic[9]
            )
            for topic in topics
        ]
        
    except Exception as e:
        logger.error(f"Error fetching topics: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch topics")
    finally:
        if conn:
            release_db_connection(conn)

@router.get("/students/{student_id}/learning-path", response_model=StudentLearningPath)
async def get_student_learning_path(student_id: int):
    """Get personalized learning path for a student"""
    conn = None
    try:
        conn = get_db_connection()
        
        with conn.cursor() as cur:
            # Get overall progress statistics
            cur.execute("""
                SELECT 
                    COUNT(*) as total_topics,
                    COUNT(CASE WHEN stp.status = 'MASTERED' THEN 1 END) as mastered,
                    COUNT(CASE WHEN stp.status = 'STRUGGLING' THEN 1 END) as struggling,
                    COUNT(CASE WHEN stp.status = 'IN_PROGRESS' THEN 1 END) as in_progress
                FROM topics t
                LEFT JOIN student_topic_progress stp ON t.id = stp.topic_id AND stp.student_id = %s
            """, (student_id,))
            
            stats = cur.fetchone()
            total_topics = stats[0]
            mastered_topics = stats[1] or 0
            struggling_topics = stats[2] or 0
            in_progress_topics = stats[3] or 0
            
            mastery_percentage = (mastered_topics / total_topics * 100) if total_topics > 0 else 0
            
            # Get recommendations using the stored function
            cur.execute("SELECT * FROM get_student_recommendations(%s) LIMIT 10", (student_id,))
            recommendations_data = cur.fetchall()
            
            recommendations = [
                LearningRecommendation(
                    topic_id=rec[0],
                    topic_name=rec[1],
                    subject=rec[2],
                    difficulty=rec[3],
                    reason=rec[4],
                    priority=rec[5]
                )
                for rec in recommendations_data
            ]
            
        return StudentLearningPath(
            student_id=student_id,
            total_topics=total_topics,
            mastered_topics=mastered_topics,
            struggling_topics=struggling_topics,
            in_progress_topics=in_progress_topics,
            mastery_percentage=round(mastery_percentage, 1),
            recommendations=recommendations
        )
        
    except Exception as e:
        logger.error(f"Error fetching learning path for student {student_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch learning path")
    finally:
        if conn:
            release_db_connection(conn)

@router.get("/students/{student_id}/progress", response_model=List[StudentTopicProgress])
async def get_student_progress(
    student_id: int,
    status: Optional[str] = Query(None, description="Filter by status"),
    subject: Optional[str] = Query(None, description="Filter by subject")
):
    """Get detailed progress for a student"""
    conn = None
    try:
        conn = get_db_connection()
        
        # Build dynamic query
        where_conditions = ["stp.student_id = %s"]
        params = [student_id]
        
        if status:
            where_conditions.append("stp.status = %s")
            params.append(status)
            
        if subject:
            where_conditions.append("t.subject = %s")
            params.append(subject)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
            SELECT stp.id, stp.student_id, stp.topic_id, stp.status, 
                   stp.current_score_avg, stp.attempts_count, stp.last_attempt_at,
                   stp.mastery_achieved_at, stp.created_at, stp.updated_at
            FROM student_topic_progress stp
            JOIN topics t ON stp.topic_id = t.id
            WHERE {where_clause}
            ORDER BY stp.updated_at DESC
        """
        
        with conn.cursor() as cur:
            cur.execute(query, params)
            progress_data = cur.fetchall()
            
        return [
            StudentTopicProgress(
                id=prog[0],
                student_id=prog[1],
                topic_id=prog[2],
                status=prog[3],
                current_score_avg=float(prog[4]),
                attempts_count=prog[5],
                last_attempt_at=prog[6],
                mastery_achieved_at=prog[7],
                created_at=prog[8],
                updated_at=prog[9]
            )
            for prog in progress_data
        ]
        
    except Exception as e:
        logger.error(f"Error fetching progress for student {student_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch student progress")
    finally:
        if conn:
            release_db_connection(conn)

@router.post("/students/{student_id}/quiz-attempts")
async def record_quiz_attempt(student_id: int, quiz_attempt: QuizAttempt):
    """Record a quiz attempt and update mastery status"""
    conn = None
    try:
        conn = get_db_connection()
        
        # Validate that the student_id in URL matches the one in request body
        if student_id != quiz_attempt.student_id:
            raise HTTPException(status_code=400, detail="Student ID mismatch")
        
        # Calculate score percentage
        score_percentage = (quiz_attempt.questions_correct / quiz_attempt.questions_total) * 100
        
        with conn.cursor() as cur:
            # Insert quiz attempt (trigger will automatically update mastery status)
            cur.execute("""
                INSERT INTO quiz_attempts 
                (student_id, topic_id, quiz_type, questions_total, questions_correct, 
                 score_percentage, time_spent_minutes, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                quiz_attempt.student_id,
                quiz_attempt.topic_id,
                quiz_attempt.quiz_type,
                quiz_attempt.questions_total,
                quiz_attempt.questions_correct,
                score_percentage,
                quiz_attempt.time_spent_minutes,
                quiz_attempt.metadata
            ))
            
            attempt_id = cur.fetchone()[0]
            conn.commit()
            
        logger.info(f"Recorded quiz attempt {attempt_id} for student {student_id}")
        return {"id": attempt_id, "score_percentage": score_percentage, "message": "Quiz attempt recorded successfully"}
        
    except Exception as e:
        logger.error(f"Error recording quiz attempt for student {student_id}: {e}")
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail="Failed to record quiz attempt")
    finally:
        if conn:
            release_db_connection(conn)

@router.get("/students/{student_id}/recommendations", response_model=List[LearningRecommendation])
async def get_student_recommendations(student_id: int, limit: int = Query(5, ge=1, le=20)):
    """Get personalized learning recommendations for a student"""
    conn = None
    try:
        conn = get_db_connection()
        
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM get_student_recommendations(%s) LIMIT %s", (student_id, limit))
            recommendations_data = cur.fetchall()
            
        return [
            LearningRecommendation(
                topic_id=rec[0],
                topic_name=rec[1],
                subject=rec[2],
                difficulty=rec[3],
                reason=rec[4],
                priority=rec[5]
            )
            for rec in recommendations_data
        ]
        
    except Exception as e:
        logger.error(f"Error fetching recommendations for student {student_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch recommendations")
    finally:
        if conn:
            release_db_connection(conn)

@router.get("/analytics/mastery-overview")
async def get_mastery_overview():
    """Get overall mastery analytics across all students"""
    conn = None
    try:
        conn = get_db_connection()
        
        with conn.cursor() as cur:
            # Get overall statistics
            cur.execute("""
                SELECT 
                    COUNT(DISTINCT stp.student_id) as total_students,
                    COUNT(DISTINCT t.id) as total_topics,
                    COUNT(CASE WHEN stp.status = 'MASTERED' THEN 1 END) as total_mastered,
                    COUNT(CASE WHEN stp.status = 'STRUGGLING' THEN 1 END) as total_struggling,
                    AVG(CASE WHEN stp.status = 'MASTERED' THEN stp.current_score_avg END) as avg_mastery_score
                FROM topics t
                LEFT JOIN student_topic_progress stp ON t.id = stp.topic_id
            """)
            
            stats = cur.fetchone()
            
            # Get subject breakdown
            cur.execute("""
                SELECT 
                    t.subject,
                    COUNT(DISTINCT t.id) as total_topics,
                    COUNT(CASE WHEN stp.status = 'MASTERED' THEN 1 END) as mastered_count,
                    AVG(CASE WHEN stp.current_score_avg > 0 THEN stp.current_score_avg END) as avg_score
                FROM topics t
                LEFT JOIN student_topic_progress stp ON t.id = stp.topic_id
                GROUP BY t.subject
                ORDER BY t.subject
            """)
            
            subject_breakdown = cur.fetchall()
            
        return {
            "overview": {
                "total_students": stats[0] or 0,
                "total_topics": stats[1] or 0,
                "total_mastered": stats[2] or 0,
                "total_struggling": stats[3] or 0,
                "avg_mastery_score": round(float(stats[4] or 0), 1)
            },
            "by_subject": [
                {
                    "subject": subj[0],
                    "total_topics": subj[1],
                    "mastered_count": subj[2] or 0,
                    "avg_score": round(float(subj[3] or 0), 1)
                }
                for subj in subject_breakdown
            ]
        }
        
    except Exception as e:
        logger.error(f"Error fetching mastery overview: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch mastery overview")
    finally:
        if conn:
            release_db_connection(conn)
