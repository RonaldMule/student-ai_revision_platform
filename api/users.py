"""
User management API endpoints for the AI Revision Platform.
Handles user profiles, role management, and user administration.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr
from typing import List, Dict, Optional, Any
import logging

from core.auth import (
    get_current_active_user, require_permission, 
    get_password_hash, verify_password
)
from core.student_progress import (
    get_user_by_id, create_user, get_student_progress_summary,
    get_study_sessions, get_student_mastery, get_weak_topics,
    get_strong_topics
)
from core.database import get_db_connection, release_db_connection

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure router
router = APIRouter(
    prefix="/api/v1/users",
    tags=["users"],
    responses={404: {"description": "Not found"}},
)

# --- Pydantic Models ---

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None

class PasswordChange(BaseModel):
    current_password: str
    new_password: str

class UserListResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    role: str

# --- API Endpoints ---

@router.get("/me/profile", response_model=Dict[str, Any])
async def get_my_profile(current_user: Dict = Depends(get_current_active_user)):
    """
    Get current user's complete profile with progress data.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        User profile with progress information
    """
    user_id = current_user["id"]
    
    # Get progress summary
    progress = get_student_progress_summary(user_id)
    
    # Get recent study sessions
    study_sessions = get_study_sessions(user_id, limit=5)
    
    # Get weak and strong topics
    weak_topics = get_weak_topics(user_id, limit=5)
    strong_topics = get_strong_topics(user_id, limit=5)
    
    return {
        "user": current_user,
        "progress": progress,
        "study_sessions": study_sessions,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics
    }

@router.put("/me/profile", response_model=Dict[str, Any])
async def update_my_profile(
    user_data: UserUpdate,
    current_user: Dict = Depends(get_current_active_user)
):
    """
    Update current user's profile.
    
    Args:
        user_data: User data to update
        current_user: Current authenticated user
        
    Returns:
        Updated user profile
    """
    user_id = current_user["id"]
    
    # Don't allow role changes through this endpoint
    if user_data.role is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role cannot be changed through this endpoint"
        )
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Build update SQL dynamically based on provided fields
            update_fields = []
            params = []
            
            if user_data.full_name is not None:
                update_fields.append("full_name = %s")
                params.append(user_data.full_name)
                
            if user_data.email is not None:
                update_fields.append("email = %s")
                params.append(user_data.email)
                
            if user_data.settings is not None:
                update_fields.append("settings = settings || %s::jsonb")
                params.append(user_data.settings)
                
            if not update_fields:
                return {"message": "No fields to update", "user": current_user}
                
            # Build and execute SQL
            sql = f"UPDATE users SET {', '.join(update_fields)} WHERE id = %s RETURNING *;"
            params.append(user_id)
            
            cur.execute(sql, params)
            updated_user = cur.fetchone()
            conn.commit()
            
            if not updated_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
                
            # Convert to dict
            user_dict = {
                "id": updated_user[0],
                "username": updated_user[1],
                "email": updated_user[2],
                "full_name": updated_user[4],
                "role": updated_user[5],
                "created_at": updated_user[6],
                "last_login": updated_user[7],
                "settings": updated_user[8]
            }
            
            return {"message": "Profile updated successfully", "user": user_dict}
    except Exception as e:
        logger.error(f"Error updating user profile: {e}")
        if conn:
            conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating profile: {str(e)}"
        )
    finally:
        if conn:
            release_db_connection(conn)

@router.put("/me/password")
async def change_my_password(
    password_data: PasswordChange,
    current_user: Dict = Depends(get_current_active_user)
):
    """
    Change current user's password.
    
    Args:
        password_data: Current and new password
        current_user: Current authenticated user
        
    Returns:
        Success message
    """
    user_id = current_user["id"]
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Verify current password
            cur.execute("SELECT password_hash FROM users WHERE id = %s", (user_id,))
            result = cur.fetchone()
            
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
                
            current_hash = result[0]
            
            if not verify_password(password_data.current_password, current_hash):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is incorrect"
                )
                
            # Update password
            new_hash = get_password_hash(password_data.new_password)
            cur.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (new_hash, user_id)
            )
            conn.commit()
            
            return {"message": "Password changed successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error changing password: {e}")
        if conn:
            conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error changing password: {str(e)}"
        )
    finally:
        if conn:
            release_db_connection(conn)

# --- Admin Endpoints ---

@router.get("/", response_model=List[UserListResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    role: Optional[str] = None,
    current_user: Dict = Depends(require_permission("manage_users"))
):
    """
    List all users (admin only).
    
    Args:
        skip: Number of users to skip
        limit: Maximum number of users to return
        role: Filter by role
        current_user: Current authenticated admin user
        
    Returns:
        List of users
    """
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            if role:
                sql = """
                SELECT id, username, email, full_name, role
                FROM users
                WHERE role = %s
                ORDER BY id
                LIMIT %s OFFSET %s;
                """
                cur.execute(sql, (role, limit, skip))
            else:
                sql = """
                SELECT id, username, email, full_name, role
                FROM users
                ORDER BY id
                LIMIT %s OFFSET %s;
                """
                cur.execute(sql, (limit, skip))
                
            users = []
            for row in cur.fetchall():
                users.append({
                    "id": row[0],
                    "username": row[1],
                    "email": row[2],
                    "full_name": row[3],
                    "role": row[4]
                })
                
            return users
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing users: {str(e)}"
        )
    finally:
        if conn:
            release_db_connection(conn)

@router.get("/{user_id}", response_model=Dict[str, Any])
async def get_user(
    user_id: int,
    current_user: Dict = Depends(require_permission("manage_users"))
):
    """
    Get user by ID (admin only).
    
    Args:
        user_id: User ID to get
        current_user: Current authenticated admin user
        
    Returns:
        User information
    """
    user = get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
        
    # Get progress summary if user is a student
    if user["role"] == "student":
        progress = get_student_progress_summary(user_id)
        return {"user": user, "progress": progress}
    else:
        return {"user": user}

@router.put("/{user_id}", response_model=Dict[str, Any])
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user: Dict = Depends(require_permission("manage_users"))
):
    """
    Update user by ID (admin only).
    
    Args:
        user_id: User ID to update
        user_data: User data to update
        current_user: Current authenticated admin user
        
    Returns:
        Updated user information
    """
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Check if user exists
            cur.execute("SELECT id FROM users WHERE id = %s", (user_id,))
            if not cur.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            # Build update SQL dynamically based on provided fields
            update_fields = []
            params = []
            
            if user_data.full_name is not None:
                update_fields.append("full_name = %s")
                params.append(user_data.full_name)
                
            if user_data.email is not None:
                update_fields.append("email = %s")
                params.append(user_data.email)
                
            if user_data.role is not None:
                update_fields.append("role = %s")
                params.append(user_data.role)
                
            if user_data.settings is not None:
                update_fields.append("settings = settings || %s::jsonb")
                params.append(user_data.settings)
                
            if not update_fields:
                return {"message": "No fields to update"}
                
            # Build and execute SQL
            sql = f"UPDATE users SET {', '.join(update_fields)} WHERE id = %s RETURNING *;"
            params.append(user_id)
            
            cur.execute(sql, params)
            updated_user = cur.fetchone()
            conn.commit()
            
            # Convert to dict
            user_dict = {
                "id": updated_user[0],
                "username": updated_user[1],
                "email": updated_user[2],
                "full_name": updated_user[4],
                "role": updated_user[5],
                "created_at": updated_user[6],
                "last_login": updated_user[7],
                "settings": updated_user[8]
            }
            
            return {"message": "User updated successfully", "user": user_dict}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        if conn:
            conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating user: {str(e)}"
        )
    finally:
        if conn:
            release_db_connection(conn)

@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    current_user: Dict = Depends(require_permission("manage_users"))
):
    """
    Delete user by ID (admin only).
    
    Args:
        user_id: User ID to delete
        current_user: Current authenticated admin user
        
    Returns:
        Success message
    """
    # Prevent self-deletion
    if user_id == current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Check if user exists
            cur.execute("SELECT id FROM users WHERE id = %s", (user_id,))
            if not cur.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            # Delete user
            cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
            conn.commit()
            
            return {"message": f"User {user_id} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        if conn:
            conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting user: {str(e)}"
        )
    finally:
        if conn:
            release_db_connection(conn)

# Add this router to the main app in main.py
