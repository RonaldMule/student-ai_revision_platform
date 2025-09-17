"""
Authentication module for the AI Revision Platform.
Handles user authentication, JWT token generation, and role-based access control.
"""

import os
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Union, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext

from core.student_progress import get_user_by_id, authenticate_user as db_authenticate_user

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 token URL
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token")

# Role definitions and permissions
ROLES = {
    "student": {
        "permissions": [
            "view_own_profile",
            "update_own_profile",
            "view_own_progress",
            "take_assessments",
            "view_documents",
            "search_documents",
        ]
    },
    "teacher": {
        "permissions": [
            "view_own_profile",
            "update_own_profile",
            "view_documents",
            "search_documents",
            "create_questions",
            "view_student_progress",
            "upload_documents",
        ]
    },
    "admin": {
        "permissions": [
            "view_own_profile",
            "update_own_profile",
            "view_documents",
            "search_documents",
            "create_questions",
            "view_student_progress",
            "upload_documents",
            "manage_users",
            "manage_system",
        ]
    }
}

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Generate a password hash."""
    return pwd_context.hash(password)

def create_access_token(data: Dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    
    Args:
        data: Data to encode in the token
        expires_delta: Optional expiration time
        
    Returns:
        JWT token string
    """
    to_encode = data.copy()
    
    # Ensure the subject claim is always a string as per JWT standards
    if "sub" in to_encode and not isinstance(to_encode["sub"], str):
        to_encode["sub"] = str(to_encode["sub"])
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def authenticate_user(username_or_email: str, password: str) -> Optional[Dict]:
    """
    Authenticate a user and return user data if valid.
    
    Args:
        username_or_email: Username or email
        password: Plain text password
        
    Returns:
        User dict if authentication successful, None otherwise
    """
    user = db_authenticate_user(username_or_email, password)
    if not user:
        return None
    return user

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict:
    """
    Get the current user from a JWT token.
    
    Args:
        token: JWT token from Authorization header
        
    Returns:
        User dict if token is valid
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Decode token without subject validation to handle integer subjects
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"verify_subject": False})
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
            
        # Convert user_id to int if it's a string (for backward compatibility)
        if isinstance(user_id, str) and user_id.isdigit():
            user_id = int(user_id)
    except jwt.PyJWTError as e:
        logger.error(f"JWT decode error: {str(e)}")
        raise credentials_exception
        
    user = get_user_by_id(user_id)
    if user is None:
        logger.error(f"User with ID {user_id} not found")
        raise credentials_exception
        
    return user

async def get_current_active_user(current_user: Dict = Depends(get_current_user)) -> Dict:
    """
    Get the current active user.
    
    Args:
        current_user: User dict from get_current_user
        
    Returns:
        User dict if user is active
        
    Raises:
        HTTPException: If user is inactive
    """
    if current_user.get("is_active", True) is False:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def has_permission(user: Dict, permission: str) -> bool:
    """
    Check if a user has a specific permission.
    
    Args:
        user: User dict
        permission: Permission string to check
        
    Returns:
        True if user has permission, False otherwise
    """
    role = user.get("role", "student")
    if role not in ROLES:
        return False
        
    return permission in ROLES[role]["permissions"]

def require_permission(permission: str):
    """
    Dependency to require a specific permission.
    
    Args:
        permission: Permission string required
        
    Returns:
        Dependency function that checks for the permission
    """
    async def permission_dependency(current_user: Dict = Depends(get_current_active_user)):
        if not has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Not enough permissions: {permission} required"
            )
        return current_user
    return permission_dependency

def is_admin(user: Dict) -> bool:
    """Check if a user is an admin."""
    return user.get("role") == "admin"

def is_teacher(user: Dict) -> bool:
    """Check if a user is a teacher."""
    return user.get("role") == "teacher" or is_admin(user)

def is_student(user: Dict) -> bool:
    """Check if a user is a student."""
    return user.get("role") == "student"

def get_user_permissions(user: Dict) -> List[str]:
    """Get all permissions for a user based on their role."""
    role = user.get("role", "student")
    if role not in ROLES:
        return []
    return ROLES[role]["permissions"]
