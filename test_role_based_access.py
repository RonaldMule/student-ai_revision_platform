#!/usr/bin/env python
"""
Test script to verify role-based access control functionality.
This script tests user registration, login, and role-based access to endpoints.
"""

import requests
import json
from typing import Dict, Any, Optional

# Base URL for API requests
BASE_URL = "http://localhost:3000/api/v1"

def print_separator():
    """Print a separator line for better readability."""
    print("\n" + "=" * 50 + "\n")

def register_user(username: str, email: str, password: str, role: str) -> Dict[str, Any]:
    """
    Register a new user with the specified role.
    
    Args:
        username: Username for the new user
        email: Email for the new user
        password: Password for the new user
        role: Role for the new user (student, teacher, admin)
        
    Returns:
        The response JSON or error message
    """
    url = f"{BASE_URL}/users/"
    data = {
        "username": username,
        "email": email,
        "password": password,
        "role": role,
        "full_name": f"Test {role.capitalize()}"
    }
    
    print(f"Registering {role} user: {username}")
    try:
        response = requests.post(url, json=data)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error registering user: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                return e.response.json()
            except:
                return {"error": str(e)}
        return {"error": str(e)}

def login_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    """
    Login a user and return the access token.
    
    Args:
        email: User's email
        password: User's password
        
    Returns:
        Dict containing access token and user info, or None if login failed
    """
    url = f"{BASE_URL}/auth/login/access-token"
    data = {
        "username": email,  # API expects email in username field
        "password": password
    }
    
    print(f"Logging in user: {email}")
    try:
        response = requests.post(url, data=data)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error logging in: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                print(e.response.json())
            except:
                print(f"Status code: {e.response.status_code}")
        return None

def test_endpoint_access(token: str, endpoint: str) -> bool:
    """
    Test if a user can access a specific endpoint.
    
    Args:
        token: Access token for authentication
        endpoint: API endpoint to test
        
    Returns:
        True if access is granted, False otherwise
    """
    url = f"{BASE_URL}{endpoint}"
    headers = {"Authorization": f"Bearer {token}"}
    
    print(f"Testing access to: {endpoint}")
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        print(f"Access granted to {endpoint}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Access denied to {endpoint}: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                print(e.response.json())
            except:
                print(f"Status code: {e.response.status_code}")
        return False

def main():
    """Main test function."""
    print("Starting role-based access control tests")
    print_separator()
    
    # Test data for different user roles
    users = [
        {"username": "student1", "email": "student1@example.com", "password": "password123", "role": "student"},
        {"username": "teacher1", "email": "teacher1@example.com", "password": "password123", "role": "teacher"},
        {"username": "admin1", "email": "admin1@example.com", "password": "password123", "role": "admin"}
    ]
    
    # Register users
    for user in users:
        result = register_user(user["username"], user["email"], user["password"], user["role"])
        print(f"Registration result: {json.dumps(result, indent=2)}")
        print_separator()
    
    # Login users and test endpoint access
    for user in users:
        login_result = login_user(user["email"], user["password"])
        
        if login_result and "access_token" in login_result:
            token = login_result["access_token"]
            user_role = user["role"]
            
            print(f"\nTesting endpoints for {user_role} role:")
            
            # Test user profile endpoint (all roles should have access)
            test_endpoint_access(token, "/users/me")
            
            # Test role-specific endpoints
            if user_role in ["teacher", "admin"]:
                test_endpoint_access(token, "/users/")  # List all users
            
            if user_role == "teacher":
                test_endpoint_access(token, "/users/students")  # List students
            
            if user_role == "admin":
                test_endpoint_access(token, "/users/by-role/student")  # Get users by role
            
            print_separator()
        else:
            print(f"Failed to login as {user['role']}")
            print_separator()

if __name__ == "__main__":
    main()
