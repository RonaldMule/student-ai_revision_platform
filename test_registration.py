#!/usr/bin/env python
"""
Test script to verify the registration endpoint is working correctly.
"""

import requests
import json
from typing import Dict, Any

# Base URL for API requests
BASE_URL = "http://localhost:3000/api/v1"

def test_registration():
    """Test the registration endpoint."""
    url = f"{BASE_URL}/auth/register"
    
    # Test data for registration
    test_user = {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "password123",
        "role": "student",
        "full_name": "Test User"
    }
    
    print(f"Testing registration endpoint: {url}")
    print(f"Request payload: {json.dumps(test_user, indent=2)}")
    
    try:
        response = requests.post(url, json=test_user)
        print(f"Status code: {response.status_code}")
        
        if response.status_code == 200:
            print("Registration successful!")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            return True
        else:
            print("Registration failed.")
            try:
                print(f"Error: {response.json()}")
            except:
                print(f"Error: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"Request error: {e}")
        return False

if __name__ == "__main__":
    test_registration()
