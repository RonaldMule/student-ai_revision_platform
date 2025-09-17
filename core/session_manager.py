"""
Session management module for the AI Revision Platform.
Handles user sessions, refresh tokens, and login tracking.
"""

import logging
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any, Tuple
import psycopg2
import psycopg2.extras
import json
from fastapi import Request

from core.database import get_db_connection, release_db_connection

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_session(user_id: int, request: Request) -> Optional[str]:
    """
    Create a new user session.
    
    Args:
        user_id: User ID
        request: FastAPI request object for extracting client info
        
    Returns:
        Session ID if successful, None otherwise
    """
    # Generate a unique session ID
    session_id = str(uuid.uuid4())
    
    # Extract client information
    user_agent = request.headers.get("user-agent", "")
    ip_address = request.client.host if request.client else None
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        ip_address = forwarded_for.split(",")[0].strip()
    
    # Determine device type from user agent
    device_type = "unknown"
    browser = "unknown"
    
    if user_agent:
        if "Mobile" in user_agent:
            device_type = "mobile"
        elif "Tablet" in user_agent:
            device_type = "tablet"
        else:
            device_type = "desktop"
            
        if "Chrome" in user_agent:
            browser = "Chrome"
        elif "Firefox" in user_agent:
            browser = "Firefox"
        elif "Safari" in user_agent:
            browser = "Safari"
        elif "Edge" in user_agent:
            browser = "Edge"
        elif "MSIE" in user_agent or "Trident" in user_agent:
            browser = "Internet Explorer"
    
    sql = """
    INSERT INTO user_sessions 
    (user_id, session_id, device_type, browser, ip_address, started_at, last_active_at)
    VALUES (%s, %s, %s, %s, %s, NOW(), NOW())
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (user_id, session_id, device_type, browser, ip_address))
            session_db_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Created new session {session_id} for user {user_id}")
            return session_id
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def end_session(session_id: str) -> bool:
    """
    End a user session.
    
    Args:
        session_id: Session ID to end
        
    Returns:
        True if successful, False otherwise
    """
    sql = """
    UPDATE user_sessions
    SET is_active = FALSE, ended_at = NOW()
    WHERE session_id = %s AND is_active = TRUE;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (session_id,))
            rows_updated = cur.rowcount
            conn.commit()
            if rows_updated > 0:
                logger.info(f"Ended session {session_id}")
                return True
            else:
                logger.warning(f"Session {session_id} not found or already ended")
                return False
    except Exception as e:
        logger.error(f"Error ending session: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            release_db_connection(conn)

def create_refresh_token(user_id: int, request: Request, expires_days: int = 30) -> Optional[str]:
    """
    Create a new refresh token for a user.
    
    Args:
        user_id: User ID
        request: FastAPI request object for extracting client info
        expires_days: Number of days until token expires
        
    Returns:
        Refresh token if successful, None otherwise
    """
    # Generate a secure random token
    token = secrets.token_urlsafe(64)
    expires_at = datetime.utcnow() + timedelta(days=expires_days)
    
    # Extract client information
    user_agent = request.headers.get("user-agent", "")
    ip_address = request.client.host if request.client else None
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        ip_address = forwarded_for.split(",")[0].strip()
    
    # Create device info JSON
    device_info = {
        "user_agent": user_agent,
        "created_at": datetime.utcnow().isoformat()
    }
    
    sql = """
    INSERT INTO refresh_tokens 
    (user_id, token, expires_at, device_info, ip_address)
    VALUES (%s, %s, %s, %s, %s)
    RETURNING id;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (user_id, token, expires_at, json.dumps(device_info), ip_address))
            token_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Created refresh token for user {user_id}")
            return token
    except Exception as e:
        logger.error(f"Error creating refresh token: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            release_db_connection(conn)

def validate_refresh_token(token: str) -> Optional[int]:
    """
    Validate a refresh token and return the associated user ID.
    
    Args:
        token: Refresh token to validate
        
    Returns:
        User ID if token is valid, None otherwise
    """
    sql = """
    SELECT user_id FROM refresh_tokens
    WHERE token = %s AND expires_at > NOW() AND revoked = FALSE;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (token,))
            result = cur.fetchone()
            if result:
                return result[0]
            else:
                logger.warning(f"Invalid or expired refresh token")
                return None
    except Exception as e:
        logger.error(f"Error validating refresh token: {e}")
        return None
    finally:
        if conn:
            release_db_connection(conn)

def revoke_refresh_token(token: str) -> bool:
    """
    Revoke a refresh token.
    
    Args:
        token: Refresh token to revoke
        
    Returns:
        True if successful, False otherwise
    """
    sql = """
    UPDATE refresh_tokens
    SET revoked = TRUE, revoked_at = NOW()
    WHERE token = %s AND revoked = FALSE;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (token,))
            rows_updated = cur.rowcount
            conn.commit()
            if rows_updated > 0:
                logger.info(f"Revoked refresh token")
                return True
            else:
                logger.warning(f"Token not found or already revoked")
                return False
    except Exception as e:
        logger.error(f"Error revoking refresh token: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            release_db_connection(conn)

def revoke_all_user_tokens(user_id: int) -> int:
    """
    Revoke all refresh tokens for a user.
    
    Args:
        user_id: User ID
        
    Returns:
        Number of tokens revoked
    """
    sql = """
    UPDATE refresh_tokens
    SET revoked = TRUE, revoked_at = NOW()
    WHERE user_id = %s AND revoked = FALSE;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (user_id,))
            rows_updated = cur.rowcount
            conn.commit()
            logger.info(f"Revoked {rows_updated} tokens for user {user_id}")
            return rows_updated
    except Exception as e:
        logger.error(f"Error revoking user tokens: {e}")
        if conn:
            conn.rollback()
        return 0
    finally:
        if conn:
            release_db_connection(conn)

def log_login_attempt(username: str, email: str, ip_address: str, user_agent: str, success: bool, failure_reason: str = None) -> None:
    """
    Log a login attempt for security monitoring.
    
    Args:
        username: Username attempted
        email: Email attempted
        ip_address: Client IP address
        user_agent: Client user agent
        success: Whether login was successful
        failure_reason: Reason for failure if unsuccessful
    """
    sql = """
    INSERT INTO login_attempts 
    (username, email, ip_address, user_agent, success, failure_reason)
    VALUES (%s, %s, %s, %s, %s, %s);
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (username, email, ip_address, user_agent, success, failure_reason))
            conn.commit()
    except Exception as e:
        logger.error(f"Error logging login attempt: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            release_db_connection(conn)

def get_active_sessions(user_id: int) -> List[Dict]:
    """
    Get all active sessions for a user.
    
    Args:
        user_id: User ID
        
    Returns:
        List of active session dictionaries
    """
    sql = """
    SELECT id, session_id, device_type, browser, ip_address, 
           started_at, last_active_at
    FROM user_sessions
    WHERE user_id = %s AND is_active = TRUE
    ORDER BY last_active_at DESC;
    """
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (user_id,))
            sessions = [dict(row) for row in cur.fetchall()]
            return sessions
    except Exception as e:
        logger.error(f"Error getting active sessions: {e}")
        return []
    finally:
        if conn:
            release_db_connection(conn)
