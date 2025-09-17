"""
Mock authentication test script.
This script tests the core authentication functionality without requiring a database connection.
"""

import sys
import os
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
import unittest
from unittest import mock

# Add parent directory to path so we can import from core
sys.path.append(str(Path(__file__).parent.parent))

# Import the mock auth module
from tests.mock_auth import (
    get_password_hash, 
    verify_password, 
    create_access_token, 
    decode_access_token,
    get_permissions_for_role,
    has_permission
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MockAuthTest(unittest.TestCase):
    """Test case for authentication functions without database."""
    
    def test_password_hashing(self):
        """Test password hashing and verification."""
        password = "securepassword123"
        
        # Hash the password
        hashed_password = get_password_hash(password)
        
        # Verify the password
        self.assertTrue(verify_password(password, hashed_password))
        self.assertFalse(verify_password("wrongpassword", hashed_password))
        
        logger.info("Password hashing and verification test passed")
    
    def test_jwt_token(self):
        """Test JWT token creation and decoding."""
        # Mock user data
        user_data = {
            "sub": "123",
            "username": "testuser",
            "email": "test@example.com",
            "role": "student"
        }
        
        # Create token with 5 minute expiration
        token = create_access_token(
            data=user_data,
            expires_delta=timedelta(minutes=5)
        )
        
        # Decode token
        decoded_data = decode_access_token(token)
        
        # Check decoded data
        self.assertEqual(decoded_data["sub"], user_data["sub"])
        self.assertEqual(decoded_data["username"], user_data["username"])
        self.assertEqual(decoded_data["email"], user_data["email"])
        self.assertEqual(decoded_data["role"], user_data["role"])
        
        logger.info("JWT token creation and decoding test passed")
    
    def test_role_permissions(self):
        """Test role-based permissions."""
        # Get permissions for different roles
        student_permissions = get_permissions_for_role("student")
        teacher_permissions = get_permissions_for_role("teacher")
        admin_permissions = get_permissions_for_role("admin")
        
        # Check that each role has the expected permissions
        self.assertIn("view_own_profile", student_permissions)
        self.assertIn("view_own_progress", student_permissions)
        
        self.assertIn("create_questions", teacher_permissions)
        self.assertIn("view_student_progress", teacher_permissions)
        
        self.assertIn("manage_users", admin_permissions)
        self.assertIn("manage_permissions", admin_permissions)
        
        # Check permission hierarchy (admin should have teacher permissions)
        for perm in teacher_permissions:
            self.assertIn(perm, admin_permissions)
        
        # Check permission checks
        self.assertTrue(has_permission("student", "view_own_profile"))
        self.assertFalse(has_permission("student", "manage_users"))
        self.assertTrue(has_permission("teacher", "view_student_progress"))
        self.assertTrue(has_permission("admin", "manage_users"))
        
        logger.info("Role-based permissions test passed")

def run_tests():
    """Run all authentication tests."""
    logger.info("Starting mock authentication tests...")
    
    # Run tests
    unittest.main(argv=['first-arg-is-ignored'], exit=False)
    
    logger.info("Mock authentication tests completed.")

if __name__ == "__main__":
    run_tests()
