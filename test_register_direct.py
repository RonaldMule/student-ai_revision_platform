#!/usr/bin/env python
"""
Test script to directly test the /auth/register endpoint on the backend.
"""

import requests
import json
import time

def test_register_direct():
    """Test the registration endpoint directly on the backend."""
    url = "http://localhost:8000/api/v1/auth/register"
    
    # Test data for registration
    test_user = {
        "full_name": "Test User Direct",
        "email": "testdirect@example.com",
        "password": "password123",
        "role": "student"
    }
    
    print(f"Testing registration endpoint directly: {url}")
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
    # Wait a moment for services to be ready
    time.sleep(2)
    test_register_direct()
