"""
Student Progress Tracking Module for AI Revision Platform.
This module handles tracking student interactions, mastery levels, and progress.
"""

import logging
import time
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any, Union
import psycopg2
import psycopg2.extras
from passlib.hash import pbkdf2_sha256

from core.database import get_db_connection, release_db_connection

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- User Management Functions ---

def create_user(username: str, email: str, password: str, full_name: str = None, role: str = "student") -> Optional[int]:
    """
    Create a new user in the system.
    
    Args:
        username: Unique username
        email: User's email address
        password: Plain text password (will be hashed)
        full_name: User's full name (optional)
        role: User role (student, teacher, admin)
        
    Returns:
        User ID if successful, None if failed
    """
    # Hash the password
    password_hash = pbkdf2_sha256.hash(password)
    
    sql = """
    INSERT INTO users (username, email, password_hash, full_name, role)
    VALUES (%s, %s, %s, %s, %s)
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (username, email, password_hash, full_name, role))
            user_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Created new user: {username} (ID: {user_id})")
            return user_id
    except psycopg2.errors.UniqueViolation:
        logger.warning(f"Username or email already exists: {username}, {email}")
        if conn:
            conn.rollback()
        return None
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def authenticate_user(username_or_email: str, password: str) -> Optional[Dict]:
    """
    Authenticate a user with username/email and password.
    
    Args:
        username_or_email: Username or email address
        password: Plain text password to verify
        
    Returns:
        User dict if authentication successful, None otherwise
    """
    sql = """
    SELECT id, username, email, password_hash, full_name, role, last_login
    FROM users
    WHERE username = %s OR email = %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (username_or_email, username_or_email))
            user_record = cur.fetchone()
            
            if not user_record:
                logger.warning(f"User not found: {username_or_email}")
                return None
                
            # Verify password
            if pbkdf2_sha256.verify(password, user_record['password_hash']):
                # Update last login time
                update_sql = "UPDATE users SET last_login = NOW() WHERE id = %s;"
                cur.execute(update_sql, (user_record['id'],))
                conn.commit()
                
                # Convert to dict and remove password hash
                user = dict(user_record)
                del user['password_hash']
                logger.info(f"User authenticated: {user['username']} (ID: {user['id']})")
                return user
            else:
                logger.warning(f"Invalid password for user: {username_or_email}")
                return None
    except Exception as e:
        logger.error(f"Error authenticating user: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Get user information by ID."""
    sql = """
    SELECT id, username, email, full_name, role, last_login, created_at, settings
    FROM users WHERE id = %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (user_id,))
            user = cur.fetchone()
            return dict(user) if user else None
    except Exception as e:
        logger.error(f"Error getting user by ID: {e}")
        return None
    finally:
        if conn:
            release_db_connection(conn)

# --- Topic Management Functions ---

def create_topic(name: str, description: str = None, parent_id: int = None, document_ids: List[int] = None) -> Optional[int]:
    """
    Create a new topic/concept for tracking.
    
    Args:
        name: Topic name
        description: Topic description
        parent_id: Parent topic ID for hierarchical topics
        document_ids: List of document IDs where this topic appears
        
    Returns:
        Topic ID if successful, None if failed
    """
    sql = """
    INSERT INTO topics (name, description, parent_id, document_ids)
    VALUES (%s, %s, %s, %s)
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (
                name, 
                description, 
                parent_id, 
                document_ids if document_ids else []
            ))
            topic_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Created new topic: {name} (ID: {topic_id})")
            return topic_id
    except psycopg2.errors.UniqueViolation:
        logger.warning(f"Topic already exists: {name}")
        if conn:
            conn.rollback()
        return None
    except Exception as e:
        logger.error(f"Error creating topic: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def get_topics(parent_id: Optional[int] = None) -> List[Dict]:
    """
    Get all topics, optionally filtered by parent_id.
    
    Args:
        parent_id: Filter topics by parent_id (None for top-level topics)
        
    Returns:
        List of topic dictionaries
    """
    if parent_id is None:
        sql = """
        SELECT id, name, description, parent_id, document_ids, created_at
        FROM topics
        ORDER BY name;
        """
        params = ()
    else:
        sql = """
        SELECT id, name, description, parent_id, document_ids, created_at
        FROM topics
        WHERE parent_id = %s
        ORDER BY name;
        """
        params = (parent_id,)
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, params)
            topics = [dict(row) for row in cur.fetchall()]
            return topics
    except Exception as e:
        logger.error(f"Error getting topics: {e}")
        return []
    finally:
        if conn:
            release_db_connection(conn)

# --- Student Mastery Tracking Functions ---

def update_topic_mastery(user_id: int, topic_id: int, mastery_delta: float, 
                        confidence_score: float = None) -> bool:
    """
    Update a student's mastery level for a specific topic.
    
    Args:
        user_id: Student user ID
        topic_id: Topic ID
        mastery_delta: Change in mastery level (-0.1 to +0.1 typically)
        confidence_score: System's confidence in this assessment
        
    Returns:
        True if successful, False otherwise
    """
    # First check if record exists
    check_sql = """
    SELECT mastery_level, assessment_count FROM student_topic_mastery
    WHERE user_id = %s AND topic_id = %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(check_sql, (user_id, topic_id))
            existing = cur.fetchone()
            
            if existing:
                # Update existing record
                current_mastery, assessment_count = existing
                new_mastery = max(0.0, min(1.0, current_mastery + mastery_delta))
                
                update_sql = """
                UPDATE student_topic_mastery
                SET mastery_level = %s,
                    confidence_score = COALESCE(%s, confidence_score),
                    assessment_count = %s,
                    last_assessed = NOW(),
                    updated_at = NOW()
                WHERE user_id = %s AND topic_id = %s;
                """
                cur.execute(update_sql, (
                    new_mastery,
                    confidence_score,
                    assessment_count + 1,
                    user_id,
                    topic_id
                ))
            else:
                # Create new record
                # Start with a small positive value if mastery_delta is positive
                initial_mastery = max(0.0, min(0.1, mastery_delta)) if mastery_delta > 0 else 0.0
                
                insert_sql = """
                INSERT INTO student_topic_mastery
                (user_id, topic_id, mastery_level, confidence_score, assessment_count)
                VALUES (%s, %s, %s, %s, 1);
                """
                cur.execute(insert_sql, (
                    user_id,
                    topic_id,
                    initial_mastery,
                    confidence_score or 0.5  # Default confidence
                ))
            
            conn.commit()
            logger.info(f"Updated mastery for user {user_id}, topic {topic_id}")
            return True
    except Exception as e:
        logger.error(f"Error updating topic mastery: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            release_db_connection(conn)

def get_student_mastery(user_id: int, topic_id: Optional[int] = None) -> Union[Dict, List[Dict]]:
    """
    Get a student's mastery levels, either for a specific topic or all topics.
    
    Args:
        user_id: Student user ID
        topic_id: Optional topic ID to filter by
        
    Returns:
        Dictionary with mastery info or list of dictionaries for all topics
    """
    if topic_id:
        sql = """
        SELECT stm.*, t.name as topic_name, t.description as topic_description
        FROM student_topic_mastery stm
        JOIN topics t ON stm.topic_id = t.id
        WHERE stm.user_id = %s AND stm.topic_id = %s;
        """
        params = (user_id, topic_id)
    else:
        sql = """
        SELECT stm.*, t.name as topic_name, t.description as topic_description
        FROM student_topic_mastery stm
        JOIN topics t ON stm.topic_id = t.id
        WHERE stm.user_id = %s
        ORDER BY stm.mastery_level DESC;
        """
        params = (user_id,)
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, params)
            if topic_id:
                result = cur.fetchone()
                return dict(result) if result else None
            else:
                return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error(f"Error getting student mastery: {e}")
        return [] if not topic_id else None
    finally:
        if conn:
            release_db_connection(conn)

# --- Study Session Functions ---

def start_study_session(user_id: int) -> Optional[int]:
    """Start a new study session for a user."""
    sql = """
    INSERT INTO study_sessions (user_id, start_time)
    VALUES (%s, NOW())
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (user_id,))
            session_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Started study session {session_id} for user {user_id}")
            return session_id
    except Exception as e:
        logger.error(f"Error starting study session: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def end_study_session(session_id: int, topics_covered: List[int] = None, 
                     documents_accessed: List[int] = None, summary: str = None) -> bool:
    """End a study session and record metrics."""
    sql = """
    UPDATE study_sessions
    SET end_time = NOW(),
        duration_minutes = EXTRACT(EPOCH FROM (NOW() - start_time)) / 60,
        topics_covered = %s,
        documents_accessed = %s,
        session_summary = %s
    WHERE id = %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (
                topics_covered or [],
                documents_accessed or [],
                summary,
                session_id
            ))
            conn.commit()
            logger.info(f"Ended study session {session_id}")
            return True
    except Exception as e:
        logger.error(f"Error ending study session: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            release_db_connection(conn)

def get_study_sessions(user_id: int, limit: int = 10) -> List[Dict]:
    """Get recent study sessions for a user."""
    sql = """
    SELECT * FROM study_sessions
    WHERE user_id = %s
    ORDER BY start_time DESC
    LIMIT %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (user_id, limit))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error(f"Error getting study sessions: {e}")
        return []
    finally:
        if conn:
            release_db_connection(conn)

# --- Question and Response Functions ---

def create_question(topic_id: int, question_text: str, question_type: str,
                   difficulty_level: int = 3, options: Dict = None,
                   correct_answer: str = None, explanation: str = None,
                   source_document_id: int = None, source_chunk_ids: List[int] = None,
                   created_by: int = None) -> Optional[int]:
    """Create a new question for assessment."""
    sql = """
    INSERT INTO questions (
        topic_id, question_text, question_type, difficulty_level,
        options, correct_answer, answer_explanation,
        source_document_id, source_chunk_ids, created_by
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (
                topic_id,
                question_text,
                question_type,
                difficulty_level,
                psycopg2.extras.Json(options) if options else None,
                correct_answer,
                explanation,
                source_document_id,
                source_chunk_ids or [],
                created_by
            ))
            question_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Created question {question_id} for topic {topic_id}")
            return question_id
    except Exception as e:
        logger.error(f"Error creating question: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def record_student_response(user_id: int, question_id: int, response_text: str,
                          is_correct: bool, confidence_level: int = None,
                          response_time_seconds: int = None,
                          ai_feedback: str = None,
                          study_session_id: int = None) -> Optional[int]:
    """Record a student's response to a question."""
    sql = """
    INSERT INTO student_responses (
        user_id, question_id, study_session_id, response_text,
        is_correct, confidence_level, response_time_seconds, ai_feedback
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (
                user_id,
                question_id,
                study_session_id,
                response_text,
                is_correct,
                confidence_level,
                response_time_seconds,
                ai_feedback
            ))
            response_id = cur.fetchone()[0]
            conn.commit()
            
            # Update the student's mastery level based on the response
            # Correct answers increase mastery, incorrect answers decrease it
            mastery_delta = 0.05 if is_correct else -0.03
            
            # Get the topic_id for this question
            cur.execute("SELECT topic_id FROM questions WHERE id = %s", (question_id,))
            topic_id = cur.fetchone()[0]
            
            # Update mastery level
            update_topic_mastery(user_id, topic_id, mastery_delta)
            
            logger.info(f"Recorded response {response_id} for user {user_id}, question {question_id}")
            return response_id
    except Exception as e:
        logger.error(f"Error recording student response: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def get_questions_for_topic(topic_id: int, difficulty_level: Optional[int] = None,
                          limit: int = 10) -> List[Dict]:
    """Get questions for a specific topic, optionally filtered by difficulty."""
    if difficulty_level:
        sql = """
        SELECT * FROM questions
        WHERE topic_id = %s AND difficulty_level = %s
        ORDER BY RANDOM()
        LIMIT %s;
        """
        params = (topic_id, difficulty_level, limit)
    else:
        sql = """
        SELECT * FROM questions
        WHERE topic_id = %s
        ORDER BY RANDOM()
        LIMIT %s;
        """
        params = (topic_id, limit)
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error(f"Error getting questions: {e}")
        return []
    finally:
        if conn:
            release_db_connection(conn)

# --- Analytics Functions ---

def get_student_progress_summary(user_id: int) -> Dict:
    """Get a summary of a student's overall progress."""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # Get average mastery across all topics
            cur.execute("""
                SELECT AVG(mastery_level) as avg_mastery
                FROM student_topic_mastery
                WHERE user_id = %s;
            """, (user_id,))
            avg_mastery = cur.fetchone()['avg_mastery'] or 0
            
            # Get total study time
            cur.execute("""
                SELECT SUM(duration_minutes) as total_study_minutes
                FROM study_sessions
                WHERE user_id = %s AND end_time IS NOT NULL;
            """, (user_id,))
            total_study_minutes = cur.fetchone()['total_study_minutes'] or 0
            
            # Get question statistics
            cur.execute("""
                SELECT 
                    COUNT(*) as total_questions,
                    SUM(CASE WHEN is_correct THEN 1 ELSE 0 END) as correct_answers,
                    AVG(CASE WHEN is_correct THEN 1 ELSE 0 END) as accuracy
                FROM student_responses
                WHERE user_id = %s;
            """, (user_id,))
            question_stats = cur.fetchone()
            
            # Get topic coverage
            cur.execute("""
                SELECT COUNT(DISTINCT topic_id) as topics_studied
                FROM student_topic_mastery
                WHERE user_id = %s;
            """, (user_id,))
            topics_studied = cur.fetchone()['topics_studied'] or 0
            
            # Get total topics
            cur.execute("SELECT COUNT(*) as total_topics FROM topics;")
            total_topics = cur.fetchone()['total_topics'] or 0
            
            return {
                'user_id': user_id,
                'avg_mastery': float(avg_mastery),
                'total_study_minutes': float(total_study_minutes),
                'total_questions': question_stats['total_questions'] or 0,
                'correct_answers': question_stats['correct_answers'] or 0,
                'accuracy': float(question_stats['accuracy'] or 0),
                'topics_studied': topics_studied,
                'total_topics': total_topics,
                'topic_coverage': topics_studied / total_topics if total_topics > 0 else 0
            }
    except Exception as e:
        logger.error(f"Error getting student progress summary: {e}")
        return {
            'user_id': user_id,
            'error': str(e)
        }
    finally:
        if conn:
            release_db_connection(conn)

def get_weak_topics(user_id: int, limit: int = 5) -> List[Dict]:
    """Get a student's weakest topics based on mastery level."""
    sql = """
    SELECT stm.*, t.name as topic_name, t.description as topic_description
    FROM student_topic_mastery stm
    JOIN topics t ON stm.topic_id = t.id
    WHERE stm.user_id = %s AND stm.assessment_count > 0
    ORDER BY stm.mastery_level ASC
    LIMIT %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (user_id, limit))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error(f"Error getting weak topics: {e}")
        return []
    finally:
        if conn:
            release_db_connection(conn)

def get_strong_topics(user_id: int, limit: int = 5) -> List[Dict]:
    """Get a student's strongest topics based on mastery level."""
    sql = """
    SELECT stm.*, t.name as topic_name, t.description as topic_description
    FROM student_topic_mastery stm
    JOIN topics t ON stm.topic_id = t.id
    WHERE stm.user_id = %s AND stm.assessment_count > 0
    ORDER BY stm.mastery_level DESC
    LIMIT %s;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (user_id, limit))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error(f"Error getting strong topics: {e}")
        return []
    finally:
        if conn:
            release_db_connection(conn)
