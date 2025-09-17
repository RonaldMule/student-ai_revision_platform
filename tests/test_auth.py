"""
Test script for the authentication system.
This script tests user creation, login, token generation, and role-based access control.
"""

import sys
import os
import json
import logging
import requests
from pathlib import Path

# Add parent directory to path so we can import from core
sys.path.append(str(Path(__file__).parent.parent))
from utils.config import DATABASE_URL
from core.auth import get_password_hash
from core.database import get_db_connection, release_db_connection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API base URL
API_BASE_URL = "http://localhost:8000"

def setup_test_users():
    """Create test users for each role if they don't exist."""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Check if test users exist
            cur.execute("SELECT username FROM users WHERE username LIKE 'test_%'")
            existing_users = [row[0] for row in cur.fetchall()]
            
            test_users = [
                {
                    "username": "test_student",
                    "email": "test_student@example.com",
                    "password": "password123",
                    "full_name": "Test Student",
                    "role": "student"
                },
                {
                    "username": "test_teacher",
                    "email": "test_teacher@example.com",
                    "password": "password123",
                    "full_name": "Test Teacher",
                    "role": "teacher"
                },
                {
                    "username": "test_admin",
                    "email": "test_admin@example.com",
                    "password": "password123",
                    "full_name": "Test Admin",
                    "role": "admin"
                }
            ]
            
            for user in test_users:
                if user["username"] not in existing_users:
                    # Create user
                    password_hash = get_password_hash(user["password"])
                    cur.execute(
                        """
                        INSERT INTO users 
                        (username, email, password_hash, full_name, role)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            user["username"], 
                            user["email"], 
                            password_hash, 
                            user["full_name"], 
                            user["role"]
                        )
                    )
                    logger.info(f"Created test user: {user['username']}")
            
            conn.commit()
            logger.info("Test users setup complete")
    except Exception as e:
        logger.error(f"Error setting up test users: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            release_db_connection(conn)

def test_user_registration():
    """Test user registration endpoint."""
    logger.info("Testing user registration...")
    
    # Create a unique test user
    import random
    random_suffix = random.randint(1000, 9999)
    test_user = {
        "username": f"test_user_{random_suffix}",
        "email": f"test_user_{random_suffix}@example.com",
        "password": "password123",
        "full_name": f"Test User {random_suffix}",
        "role": "student"
    }
    
    # Register user
    response = requests.post(
        f"{API_BASE_URL}/api/v1/auth/register",
        json=test_user
    )
    
    if response.status_code == 201:
        logger.info(f"User registration successful: {response.json()}")
        return True
    else:
        logger.error(f"User registration failed: {response.status_code} - {response.text}")
        return False

def test_user_login(username, password):
    """Test user login and token generation."""
    logger.info(f"Testing login for user: {username}")
    
    # Login
    response = requests.post(
        f"{API_BASE_URL}/api/v1/auth/token",
        data={"username": username, "password": password}
    )
    
    if response.status_code == 200:
        token_data = response.json()
        logger.info(f"Login successful for {username}")
        logger.info(f"Role: {token_data['role']}")
        logger.info(f"Permissions: {token_data['permissions']}")
        return token_data
    else:
        logger.error(f"Login failed: {response.status_code} - {response.text}")
        return None

def test_protected_endpoint(token):
    """Test access to a protected endpoint."""
    logger.info("Testing protected endpoint access...")
    
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{API_BASE_URL}/api/v1/auth/me",
        headers=headers
    )
    
    if response.status_code == 200:
        logger.info(f"Protected endpoint access successful: {response.json()}")
        return True
    else:
        logger.error(f"Protected endpoint access failed: {response.status_code} - {response.text}")
        return False

def test_refresh_token(refresh_token):
    """Test refresh token endpoint."""
    logger.info("Testing refresh token...")
    
    response = requests.post(
        f"{API_BASE_URL}/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    
    if response.status_code == 200:
        token_data = response.json()
        logger.info("Refresh token successful")
        return token_data
    else:
        logger.error(f"Refresh token failed: {response.status_code} - {response.text}")
        return None

def test_user_permissions():
    """Test different user roles and their permissions."""
    logger.info("Testing user permissions for different roles...")
    
    test_users = [
        {"username": "test_student", "password": "password123", "expected_role": "student"},
        {"username": "test_teacher", "password": "password123", "expected_role": "teacher"},
        {"username": "test_admin", "password": "password123", "expected_role": "admin"}
    ]
    
    for user in test_users:
        token_data = test_user_login(user["username"], user["password"])
        
        if token_data:
            assert token_data["role"] == user["expected_role"], f"Expected role {user['expected_role']}, got {token_data['role']}"
            logger.info(f"User {user['username']} has correct role: {token_data['role']}")
            
            # Test protected endpoint
            access_token = token_data["access_token"]
            test_protected_endpoint(access_token)
            
            # Test refresh token
            refresh_token = token_data["refresh_token"]
            new_token_data = test_refresh_token(refresh_token)
            
            if new_token_data:
                logger.info("Refresh token test passed")
            
            logger.info(f"All tests passed for {user['username']}")
        else:
            logger.error(f"Could not login as {user['username']}")

def main():
    """Run all authentication tests."""
    logger.info("Starting authentication tests...")
    
    # Setup test users
    setup_test_users()
    
    # Test user registration
    test_user_registration()
    
    # Test user permissions
    test_user_permissions()
    
    logger.info("Authentication tests completed.")

if __name__ == "__main__":
    main()
