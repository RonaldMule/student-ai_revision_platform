#!/usr/bin/env python
"""
Test script for the authentication API endpoints.
This script tests the registration, login, token refresh, and session management endpoints.
"""

import requests
import logging
import time
import random
import json
import os
import jwt
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configure base URL for the server
SERVER_URL = "http://localhost:8000"

# Auth endpoints have the /api/v1/auth prefix based on the router configuration
AUTH_BASE_URL = "http://localhost:8000/api/v1/auth"

# JWT Secret key - must match the one in core/auth.py
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"

def debug_token(token):
    """Decode and debug a JWT token."""
    try:
        # Try to decode without verification first to see what's in the token
        unverified_payload = jwt.decode(token, options={"verify_signature": False})
        logger.info(f"Token payload (unverified): {json.dumps(unverified_payload, indent=2)}")
        
        # Check if 'sub' is an integer and convert it to string for PyJWT
        if 'sub' in unverified_payload and isinstance(unverified_payload['sub'], int):
            logger.info(f"Found integer 'sub' claim: {unverified_payload['sub']}")
            logger.info("This is the root cause of the issue - PyJWT expects string subjects")
        
        # Now try to decode with verification but allow integer sub
        try:
            # Use the same secret key but don't validate the subject type
            verified_payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"verify_subject": False})
            logger.info(f"Token verified successfully with our secret key (ignoring subject type)")
            logger.info(f"Token payload (verified): {json.dumps(verified_payload, indent=2)}")
            
            # Check expiration
            if 'exp' in verified_payload:
                exp_time = datetime.fromtimestamp(verified_payload['exp'])
                now = datetime.utcnow()
                logger.info(f"Token expires at: {exp_time} (UTC)")
                logger.info(f"Current time: {now} (UTC)")
                logger.info(f"Time until expiration: {exp_time - now}")
            
            return True
        except jwt.PyJWTError as e:
            logger.error(f"Token verification failed: {str(e)}")
            return False
    except Exception as e:
        logger.error(f"Error decoding token: {str(e)}")
        return False

# Test user data
TEST_USER = {
    "username": f"testuser_{int(time.time())}",  # Unique username
    "email": f"test_{int(time.time())}@example.com",  # Unique email
    "password": "Test@123",
    "full_name": "Test User"
}

def test_register():
    """Test user registration endpoint."""
    logger.info(f"Testing user registration with username: {TEST_USER['username']}")
    
    response = requests.post(
        f"{AUTH_BASE_URL}/register",
        json=TEST_USER
    )
    
    if response.status_code == 201:
        logger.info("User registration successful")
        return response.json()
    else:
        logger.error(f"User registration failed: {response.status_code} - {response.text}")
        return None

def test_login():
    """Test user login endpoint."""
    logger.info(f"Testing user login with username: {TEST_USER['username']}")
    
    # OAuth2 requires form data, not JSON
    login_data = {
        "username": TEST_USER["username"],
        "password": TEST_USER["password"]
    }
    
    response = requests.post(
        f"{AUTH_BASE_URL}/token",
        data=login_data  # Use form data, not JSON
    )
    
    if response.status_code == 200:
        logger.info("User login successful")
        return response.json()
    else:
        logger.error(f"User login failed: {response.status_code} - {response.text}")
        return None

def test_refresh_token(refresh_token):
    """Test token refresh endpoint."""
    logger.info("Testing token refresh")
    
    # Print refresh token for debugging
    logger.info(f"Using refresh token: {refresh_token[:20]}...")
    
    response = requests.post(
        f"{AUTH_BASE_URL}/refresh",
        json={"refresh_token": refresh_token}
    )
    
    if response.status_code == 200:
        logger.info("Token refresh successful")
        result = response.json()
        # Print new access token
        if 'access_token' in result:
            logger.info(f"New access token: {result['access_token'][:20]}...")
        return result
    else:
        logger.error(f"Token refresh failed: {response.status_code} - {response.text}")
        return None

def test_get_sessions(access_token):
    """Test get user sessions endpoint."""
    logger.info("Testing get user sessions")
    
    # Debug the token first
    logger.info("Debugging access token for sessions endpoint...")
    debug_token(access_token)
    
    headers = {"Authorization": f"Bearer {access_token}"}
    
    response = requests.get(
        f"{AUTH_BASE_URL}/sessions",
        headers=headers
    )
    
    if response.status_code == 200:
        logger.info("Get sessions successful")
        return response.json()
    else:
        logger.error(f"Get sessions failed: {response.status_code} - {response.text}")
        return None

def test_revoke_session(access_token, session_id):
    """Test session revocation endpoint."""
    logger.info(f"Testing revoke session with ID: {session_id}")
    
    headers = {"Authorization": f"Bearer {access_token}"}
    
    response = requests.post(
        f"{AUTH_BASE_URL}/sessions/{session_id}/revoke",
        headers=headers
    )
    
    if response.status_code == 200:
        logger.info("Revoke session successful")
        return response.json()
    else:
        logger.error(f"Revoke session failed: {response.status_code} - {response.text}")
        return None

def test_logout(access_token):
    """Test user logout endpoint."""
    logger.info("Testing user logout")
    
    # Debug the token first
    logger.info("Debugging access token for logout endpoint...")
    debug_token(access_token)
    
    headers = {"Authorization": f"Bearer {access_token}"}
    
    response = requests.post(
        f"{AUTH_BASE_URL}/logout",
        headers=headers
    )
    
    if response.status_code == 200:
        logger.info("User logout successful")
        return response.json()
    else:
        logger.error(f"User logout failed: {response.status_code} - {response.text}")
        return None

def test_get_user_profile(access_token):
    """Test get user profile endpoint."""
    logger.info("Testing get user profile")
    
    # Debug the token first
    logger.info("Debugging access token...")
    debug_token(access_token)
    
    headers = {"Authorization": f"Bearer {access_token}"}
    logger.info(f"Headers: {headers}")
    
    # The correct endpoint is /me according to the API router
    response = requests.get(
        f"{AUTH_BASE_URL}/me",
        headers=headers
    )
    
    # Debug response
    logger.info(f"Response status: {response.status_code}")
    logger.info(f"Response headers: {response.headers}")
    
    if response.status_code == 200:
        logger.info("Get user profile successful")
        return response.json()
    else:
        logger.error(f"Get user profile failed: {response.status_code} - {response.text}")
        return None

def run_tests():
    """Run all tests."""
    logger.info("Starting authentication API tests...")
    
    # Test registration
    register_result = test_register()
    if not register_result:
        logger.error("Registration test failed, stopping tests")
        return
    
    # Test login
    login_result = test_login()
    if not login_result:
        logger.error("Login test failed, stopping tests")
        return
    
    access_token = login_result.get("access_token")
    refresh_token = login_result.get("refresh_token")
    
    # Print the tokens for debugging
    logger.info(f"Access token: {access_token[:20]}...")
    logger.info(f"Refresh token: {refresh_token[:20]}...")
    
    if not access_token or not refresh_token:
        logger.error("Login response missing tokens, stopping tests")
        return
    
    # Test token refresh first to get a fresh token
    refresh_result = test_refresh_token(refresh_token)
    if not refresh_result:
        logger.warning("Token refresh test failed")
    else:
        # Update access token with the new one
        access_token = refresh_result.get("access_token", access_token)
        logger.info(f"Using refreshed access token for subsequent tests")
    
    # Test get user profile with the refreshed token
    profile_result = test_get_user_profile(access_token)
    if not profile_result:
        logger.warning("Get user profile test failed")
    
    # Test get sessions
    sessions_result = test_get_sessions(access_token)
    if not sessions_result:
        logger.warning("Get sessions test failed")
    else:
        # Test revoke session if we have sessions
        sessions = sessions_result.get("sessions", [])
        if sessions:
            session_id = sessions[0].get("session_id")
            if session_id:
                revoke_result = test_revoke_session(access_token, session_id)
                if not revoke_result:
                    logger.warning("Revoke session test failed")
    
    # Test logout
    logout_result = test_logout(access_token)
    if not logout_result:
        logger.warning("Logout test failed")
    
    logger.info("Authentication API tests completed")

if __name__ == "__main__":
    run_tests()
