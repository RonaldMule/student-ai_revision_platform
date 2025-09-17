"""
Mock authentication module for testing.
This provides simplified versions of the authentication functions for testing.
"""

import hashlib
import base64
import json
import time
from datetime import datetime, timedelta

# Secret key for JWT token signing (for testing only)
SECRET_KEY = "test_secret_key_not_for_production"

# Role permissions
ROLE_PERMISSIONS = {
    "student": [
        "view_own_profile",
        "view_own_progress",
        "submit_answers",
        "view_own_documents"
    ],
    "teacher": [
        "view_own_profile",
        "view_student_profiles",
        "view_student_progress",
        "create_questions",
        "grade_answers",
        "upload_documents",
        "view_documents"
    ],
    "admin": [
        "view_own_profile",
        "view_student_profiles",  # Added to match teacher permissions
        "view_student_progress",  # Added to match teacher permissions
        "view_all_profiles",
        "manage_users",
        "manage_permissions",
        "view_all_progress",
        "create_questions",
        "grade_answers",
        "upload_documents",
        "view_documents",         # Added to match teacher permissions
        "view_all_documents",
        "delete_documents",
        "system_configuration"
    ]
}

def get_password_hash(password: str) -> str:
    """Create a simple hash of the password (for testing only)."""
    # In a real implementation, we would use passlib with bcrypt
    # This is a simplified version for testing
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return get_password_hash(plain_password) == hashed_password

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    """Create a simple JWT-like token (for testing only)."""
    to_encode = data.copy()
    
    # Set expiration
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    
    # For testing purposes, set expiration far in the future
    expire = datetime.utcnow() + timedelta(hours=24)
    
    to_encode.update({"exp": expire.timestamp()})
    
    # In a real implementation, we would use PyJWT
    # This is a simplified version for testing
    encoded_jwt = base64.b64encode(json.dumps(to_encode).encode()).decode()
    
    # Add a signature (very simplified, not secure)
    signature = hashlib.sha256((encoded_jwt + SECRET_KEY).encode()).hexdigest()
    
    return f"{encoded_jwt}.{signature}"

def decode_access_token(token: str) -> dict:
    """Decode a JWT-like token (for testing only)."""
    try:
        # Split token and signature
        encoded_jwt, signature = token.split(".")
        
        # Verify signature
        expected_signature = hashlib.sha256((encoded_jwt + SECRET_KEY).encode()).hexdigest()
        if signature != expected_signature:
            raise ValueError("Invalid signature")
        
        # Decode payload
        payload = json.loads(base64.b64decode(encoded_jwt).decode())
        
        # Check expiration
        if "exp" in payload and payload["exp"] < time.time():
            raise ValueError("Token expired")
        
        return payload
    except Exception as e:
        raise ValueError(f"Invalid token: {str(e)}")

def get_permissions_for_role(role: str) -> list:
    """Get permissions for a role."""
    return ROLE_PERMISSIONS.get(role, [])

def has_permission(role: str, permission: str) -> bool:
    """Check if a role has a specific permission."""
    return permission in get_permissions_for_role(role)

def create_refresh_token() -> str:
    """Create a simple refresh token (for testing only)."""
    # In a real implementation, we would use a secure random generator
    # This is a simplified version for testing
    token_bytes = hashlib.sha256(str(time.time()).encode()).digest()
    return base64.b64encode(token_bytes).decode()

def get_current_user_from_token(token: str) -> dict:
    """Get current user from token."""
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise ValueError("Token does not contain user ID")
        
        # In a real implementation, we would fetch the user from the database
        # This is a simplified version for testing
        return {
            "id": user_id,
            "username": payload.get("username"),
            "email": payload.get("email"),
            "role": payload.get("role", "student")
        }
    except Exception as e:
        raise ValueError(f"Invalid token: {str(e)}")
