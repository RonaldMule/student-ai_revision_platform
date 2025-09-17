"""
Authentication API endpoints for the AI Revision Platform.
Handles user registration, login, and token generation.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response, Cookie
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta

from core.auth import (
    authenticate_user, create_access_token, get_current_active_user,
    get_user_permissions, ACCESS_TOKEN_EXPIRE_MINUTES
)
from core.student_progress import create_user, get_user_by_id
from core.session_manager import (
    create_session, end_session, create_refresh_token,
    validate_refresh_token, revoke_refresh_token, revoke_all_user_tokens,
    log_login_attempt, get_active_sessions
)

# Configure router
router = APIRouter(
    prefix="/api/v1/auth",
    tags=["authentication"],
    responses={404: {"description": "Not found"}},
)

# --- Pydantic Models ---

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None
    role: str = "student"
    
    @validator('role')
    def validate_role(cls, v):
        allowed_roles = ["student", "teacher", "admin"]
        if v not in allowed_roles:
            raise ValueError(f"Role must be one of: {', '.join(allowed_roles)}")
        return v

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    user_id: int
    username: str
    email: str
    role: str
    permissions: List[str]

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    role: str
    last_login: Optional[datetime] = None
    created_at: datetime

class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None
    
    @validator('new_password')
    def validate_password(cls, v, values):
        if v is not None and len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if v is not None and 'current_password' not in values:
            raise ValueError("Current password is required to set a new password")
        return v

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# --- API Endpoints ---

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserCreate):
    """
    Register a new user.
    
    Args:
        user_data: User registration data
        
    Returns:
        Created user information
        
    Raises:
        HTTPException: If username or email already exists
    """
    # Create user in database
    user_id = create_user(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password,
        full_name=user_data.full_name,
        role=user_data.role
    )
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists"
        )
    
    # Get created user
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving created user"
        )
    
    return user

@router.post("/token", response_model=Token)
async def login_for_access_token(request: Request, response: Response, form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Get an access token for authentication.
    
    Args:
        request: FastAPI request object
        response: FastAPI response object
        form_data: OAuth2 form with username and password
        
    Returns:
        JWT token and user information
        
    Raises:
        HTTPException: If authentication fails
    """
    # Extract client information for logging
    ip_address = request.client.host if request.client else "unknown"
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        ip_address = forwarded_for.split(",")[0].strip()
    user_agent = request.headers.get("user-agent", "")
    
    # Authenticate user
    user = authenticate_user(form_data.username, form_data.password)
    
    if not user:
        # Log failed login attempt
        log_login_attempt(
            username=form_data.username,
            email=form_data.username,  # Could be email or username
            ip_address=ip_address,
            user_agent=user_agent,
            success=False,
            failure_reason="Incorrect username or password"
        )
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Log successful login attempt
    log_login_attempt(
        username=user["username"],
        email=user["email"],
        ip_address=ip_address,
        user_agent=user_agent,
        success=True
    )
    
    # Create session
    session_id = create_session(user["id"], request)
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"]},
        expires_delta=access_token_expires
    )
    
    # Create refresh token
    refresh_token = create_refresh_token(user["id"], request)
    
    # Get user permissions
    permissions = get_user_permissions(user)
    
    # Set session cookie
    if session_id:
        response.set_cookie(
            key="session_id",
            value=session_id,
            httponly=True,
            secure=True,  # Set to False for development without HTTPS
            samesite="lax",
            max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60  # in seconds
        )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # in seconds
        "user_id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
        "permissions": permissions
    }

@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: Dict = Depends(get_current_active_user)):
    """
    Get current user profile.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        User profile information
    """
    return current_user

@router.get("/permissions")
async def read_user_permissions(current_user: Dict = Depends(get_current_active_user)):
    """
    Get current user permissions.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        List of user permissions
    """
    permissions = get_user_permissions(current_user)
    return {"permissions": permissions}

@router.post("/refresh", response_model=Token)
async def refresh_access_token(request: Request, refresh_data: RefreshTokenRequest):
    """
    Get a new access token using a refresh token.
    
    Args:
        request: FastAPI request object
        refresh_data: Refresh token data
        
    Returns:
        New JWT token and user information
        
    Raises:
        HTTPException: If refresh token is invalid
    """
    # Validate refresh token
    user_id = validate_refresh_token(refresh_data.refresh_token)
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user information
    user = get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Create new access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"]},
        expires_delta=access_token_expires
    )
    
    # Create new refresh token
    new_refresh_token = create_refresh_token(user["id"], request)
    
    # Revoke old refresh token
    revoke_refresh_token(refresh_data.refresh_token)
    
    # Get user permissions
    permissions = get_user_permissions(user)
    
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # in seconds
        "user_id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
        "permissions": permissions
    }

@router.post("/logout")
async def logout(request: Request, response: Response, session_id: Optional[str] = Cookie(None), current_user: Dict = Depends(get_current_active_user)):
    """
    Logout a user by ending their session and revoking refresh tokens.
    
    Args:
        request: FastAPI request object
        response: FastAPI response object
        session_id: Session ID from cookie
        current_user: Current authenticated user
        
    Returns:
        Success message
    """
    # End session if session_id is provided
    if session_id:
        end_session(session_id)
        
        # Clear session cookie
        response.delete_cookie(key="session_id")
    
    # Revoke all refresh tokens for the user
    tokens_revoked = revoke_all_user_tokens(current_user["id"])
    
    return {
        "message": "Logout successful",
        "tokens_revoked": tokens_revoked
    }

@router.get("/sessions")
async def get_user_sessions(current_user: Dict = Depends(get_current_active_user)):
    """
    Get all active sessions for the current user.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        List of active sessions
    """
    sessions = get_active_sessions(current_user["id"])
    return {"sessions": sessions}

@router.post("/sessions/{session_id}/revoke")
async def revoke_session(session_id: str, current_user: Dict = Depends(get_current_active_user)):
    """
    Revoke a specific session.
    
    Args:
        session_id: Session ID to revoke
        current_user: Current authenticated user
        
    Returns:
        Success message
    """
    success = end_session(session_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or already ended"
        )
    
    return {"message": "Session revoked successfully"}

# Add this router to the main app in main.py
