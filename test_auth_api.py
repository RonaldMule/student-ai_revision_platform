#!/usr/bin/env python3
"""
Interactive test script for the Authentication API
This script allows you to test the authentication API endpoints interactively.
"""

import requests
import json
import time
import os
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API base URL
API_URL = "http://localhost:8000/api/v1/auth"

class AuthAPITester:
    def __init__(self):
        self.access_token = None
        self.refresh_token = None
        self.user_id = None
        self.username = None
        self.session_id = None
    
    def register_user(self, username, email, password, role="student"):
        """Register a new user"""
        logger.info(f"Registering user: {username}")
        
        user_data = {
            "username": username,
            "email": email,
            "password": password,
            "role": role
        }
        
        response = requests.post(f"{API_URL}/register", json=user_data)
        self._print_response(response)
        
        if response.status_code == 201:
            logger.info("User registration successful")
            return response.json()
        else:
            logger.error(f"User registration failed: {response.status_code} - {response.text}")
            return None
    
    def login(self, username, password):
        """Login and get access token"""
        logger.info(f"Logging in as: {username}")
        
        # OAuth2 requires form data, not JSON
        login_data = {
            "username": username,
            "password": password
        }
        
        response = requests.post(f"{API_URL}/token", data=login_data)
        self._print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            self.access_token = data["access_token"]
            self.refresh_token = data["refresh_token"]
            self.user_id = data["user_id"]
            self.username = data["username"]
            logger.info(f"Login successful for user: {self.username} (ID: {self.user_id})")
            logger.info(f"Access token: {self.access_token[:20]}...")
            logger.info(f"Refresh token: {self.refresh_token[:20]}...")
            return data
        else:
            logger.error(f"Login failed: {response.status_code} - {response.text}")
            return None
    
    def get_user_profile(self):
        """Get current user profile"""
        if not self.access_token:
            logger.error("No access token available. Please login first.")
            return None
        
        logger.info("Getting user profile")
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        response = requests.get(f"{API_URL}/me", headers=headers)
        self._print_response(response)
        
        if response.status_code == 200:
            logger.info("Got user profile successfully")
            return response.json()
        else:
            logger.error(f"Failed to get user profile: {response.status_code} - {response.text}")
            return None
    
    def get_user_permissions(self):
        """Get current user permissions"""
        if not self.access_token:
            logger.error("No access token available. Please login first.")
            return None
        
        logger.info("Getting user permissions")
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        response = requests.get(f"{API_URL}/permissions", headers=headers)
        self._print_response(response)
        
        if response.status_code == 200:
            logger.info("Got user permissions successfully")
            return response.json()
        else:
            logger.error(f"Failed to get user permissions: {response.status_code} - {response.text}")
            return None
    
    def refresh_token(self):
        """Refresh access token"""
        if not self.refresh_token:
            logger.error("No refresh token available. Please login first.")
            return None
        
        logger.info("Refreshing access token")
        
        response = requests.post(
            f"{API_URL}/refresh",
            json={"refresh_token": self.refresh_token}
        )
        self._print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            self.access_token = data["access_token"]
            self.refresh_token = data["refresh_token"]
            logger.info("Token refreshed successfully")
            logger.info(f"New access token: {self.access_token[:20]}...")
            return data
        else:
            logger.error(f"Failed to refresh token: {response.status_code} - {response.text}")
            return None
    
    def get_sessions(self):
        """Get user sessions"""
        if not self.access_token:
            logger.error("No access token available. Please login first.")
            return None
        
        logger.info("Getting user sessions")
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        response = requests.get(f"{API_URL}/sessions", headers=headers)
        self._print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            sessions = data.get("sessions", [])
            if sessions:
                self.session_id = sessions[0].get("session_id")
                logger.info(f"Got {len(sessions)} sessions")
                logger.info(f"Current session ID: {self.session_id}")
            else:
                logger.info("No active sessions found")
            return data
        else:
            logger.error(f"Failed to get sessions: {response.status_code} - {response.text}")
            return None
    
    def revoke_session(self, session_id=None):
        """Revoke a specific session"""
        if not self.access_token:
            logger.error("No access token available. Please login first.")
            return None
        
        session_id = session_id or self.session_id
        if not session_id:
            logger.error("No session ID available. Get sessions first.")
            return None
        
        logger.info(f"Revoking session: {session_id}")
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        response = requests.post(
            f"{API_URL}/sessions/{session_id}/revoke",
            headers=headers
        )
        self._print_response(response)
        
        if response.status_code == 200:
            logger.info("Session revoked successfully")
            if session_id == self.session_id:
                self.session_id = None
            return response.json()
        else:
            logger.error(f"Failed to revoke session: {response.status_code} - {response.text}")
            return None
    
    def logout(self):
        """Logout user"""
        if not self.access_token:
            logger.error("No access token available. Please login first.")
            return None
        
        logger.info("Logging out")
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        response = requests.post(f"{API_URL}/logout", headers=headers)
        self._print_response(response)
        
        if response.status_code == 200:
            logger.info("Logout successful")
            self.access_token = None
            self.refresh_token = None
            self.session_id = None
            return response.json()
        else:
            logger.error(f"Logout failed: {response.status_code} - {response.text}")
            return None
    
    def _print_response(self, response):
        """Print response details"""
        logger.info(f"Response status: {response.status_code}")
        logger.info(f"Response headers: {response.headers}")
        
        try:
            if response.text:
                logger.info(f"Response body: {json.dumps(response.json(), indent=2)}")
        except json.JSONDecodeError:
            if response.text:
                logger.info(f"Response text: {response.text}")

def interactive_test():
    """Run interactive tests"""
    tester = AuthAPITester()
    
    while True:
        print("\n=== Authentication API Tester ===")
        print("1. Register a new user")
        print("2. Login")
        print("3. Get user profile")
        print("4. Get user permissions")
        print("5. Refresh token")
        print("6. Get sessions")
        print("7. Revoke session")
        print("8. Logout")
        print("9. Exit")
        
        choice = input("\nEnter your choice (1-9): ")
        
        if choice == "1":
            username = input("Enter username: ")
            email = input("Enter email: ")
            password = input("Enter password: ")
            role = input("Enter role (student/teacher/admin) [student]: ") or "student"
            tester.register_user(username, email, password, role)
        
        elif choice == "2":
            username = input("Enter username: ")
            password = input("Enter password: ")
            tester.login(username, password)
        
        elif choice == "3":
            tester.get_user_profile()
        
        elif choice == "4":
            tester.get_user_permissions()
        
        elif choice == "5":
            tester.refresh_token()
        
        elif choice == "6":
            tester.get_sessions()
        
        elif choice == "7":
            session_id = input("Enter session ID (leave empty for current session): ")
            tester.revoke_session(session_id if session_id else None)
        
        elif choice == "8":
            tester.logout()
        
        elif choice == "9":
            print("Exiting...")
            break
        
        else:
            print("Invalid choice. Please try again.")
        
        # Pause to see results
        input("\nPress Enter to continue...")

if __name__ == "__main__":
    interactive_test()
