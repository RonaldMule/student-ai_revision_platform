# AI Revision Platform - Authentication System Documentation

## Overview

This document provides a comprehensive overview of the authentication system implemented for the AI Revision Platform. The system includes user authentication with JWT tokens, role-based access control, session management, and secure password handling.

## Core Components

### 1. Authentication Module (`core/auth.py`)

The authentication module provides the core functionality for user authentication:

- Password hashing and verification using bcrypt via passlib
- JWT token generation and validation
- Role-based permission definitions and checks
- User authentication utilities

Key functions:
- `get_password_hash(password)`: Securely hashes passwords using bcrypt
- `verify_password(plain_password, hashed_password)`: Verifies a password against its hash
- `create_access_token(data, expires_delta)`: Creates a JWT access token
- `decode_access_token(token)`: Decodes and validates a JWT token
- `get_permissions_for_role(role)`: Returns permissions for a specific role
- `has_permission(role, permission)`: Checks if a role has a specific permission

### 2. Session Management (`core/session_manager.py`)

The session management module handles user sessions and refresh tokens:

- Creating and ending user sessions
- Generating, validating, and revoking refresh tokens
- Tracking login attempts for security monitoring
- Managing active sessions for a user

Key functions:
- `create_session(user_id, user_agent, ip_address)`: Creates a new user session
- `end_session(session_id)`: Ends a user session
- `create_refresh_token(session_id)`: Creates a refresh token for a session
- `validate_refresh_token(token)`: Validates a refresh token
- `revoke_refresh_token(token)`: Revokes a refresh token
- `log_login_attempt(username, success, ip_address, user_agent)`: Logs login attempts
- `get_active_sessions(user_id)`: Gets active sessions for a user

### 3. API Endpoints (`api/auth.py`)

The authentication API provides endpoints for user authentication:

- User registration
- User login with JWT token issuance
- Token refresh using refresh tokens
- User logout with session termination
- Session management

Key endpoints:
- `POST /api/v1/auth/register`: Register a new user
- `POST /api/v1/auth/token`: Login and get access token
- `POST /api/v1/auth/refresh`: Refresh access token
- `POST /api/v1/auth/logout`: Logout and end session
- `GET /api/v1/auth/sessions`: Get active sessions
- `POST /api/v1/auth/sessions/{session_id}/revoke`: Revoke a session

### 4. User Management (`api/users.py`)

The user management API provides endpoints for user profile management:

- User profile retrieval and update
- Password change
- User listing, detail retrieval, update, and deletion (admin only)

Key endpoints:
- `GET /api/v1/users/me`: Get current user profile
- `PUT /api/v1/users/me`: Update current user profile
- `POST /api/v1/users/me/password`: Change current user password
- `GET /api/v1/users`: List all users (admin only)
- `GET /api/v1/users/{user_id}`: Get user details (admin only)
- `PUT /api/v1/users/{user_id}`: Update user (admin only)
- `DELETE /api/v1/users/{user_id}`: Delete user (admin only)

### 5. Middleware (`core/middleware.py`)

Custom middleware for request logging, security headers, and session tracking:

- Request logging with timing and client IP extraction
- Security headers for HTTP responses
- Session activity tracking

Key middleware:
- `RequestLoggingMiddleware`: Logs request details
- `SecurityHeadersMiddleware`: Adds security headers to responses
- `SessionActivityMiddleware`: Updates session last active timestamp

## Database Schema

The authentication system uses the following database tables:

### 1. Users Table

```sql
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) NOT NULL DEFAULT 'student',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT TRUE
);
```

### 2. Refresh Tokens Table

```sql
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id SERIAL PRIMARY KEY,
    token VARCHAR(255) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    revoked BOOLEAN DEFAULT FALSE,
    CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### 3. User Sessions Table

```sql
CREATE TABLE IF NOT EXISTS user_sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    user_id INTEGER NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    device_type VARCHAR(50),
    browser VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_active_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE,
    CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### 4. Permission Groups Tables

```sql
CREATE TABLE IF NOT EXISTS permission_groups (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    permissions JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS user_permission_groups (
    user_id INTEGER NOT NULL,
    group_id INTEGER NOT NULL,
    PRIMARY KEY (user_id, group_id),
    CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_group FOREIGN KEY (group_id) REFERENCES permission_groups(id) ON DELETE CASCADE
);
```

### 5. Login Attempts Table

```sql
CREATE TABLE IF NOT EXISTS login_attempts (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    success BOOLEAN NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);
```

## Role-Based Access Control

The system defines three primary roles with associated permissions:

### 1. Student Role

Permissions:
- `view_own_profile`: View own user profile
- `view_own_progress`: View own learning progress
- `submit_answers`: Submit answers to questions
- `view_own_documents`: View own documents

### 2. Teacher Role

Permissions:
- All student permissions
- `view_student_profiles`: View student profiles
- `view_student_progress`: View student progress
- `create_questions`: Create questions
- `grade_answers`: Grade student answers
- `upload_documents`: Upload documents
- `view_documents`: View all documents

### 3. Admin Role

Permissions:
- All teacher permissions
- `view_all_profiles`: View all user profiles
- `manage_users`: Create, update, delete users
- `manage_permissions`: Manage user permissions
- `view_all_progress`: View all student progress
- `view_all_documents`: View all documents
- `delete_documents`: Delete documents
- `system_configuration`: Configure system settings

## Security Features

The authentication system includes several security features:

- Password hashing using bcrypt via passlib
- JWT tokens with configurable expiration
- Refresh tokens for session persistence
- Session tracking with device and IP information
- Login attempt logging for security monitoring
- Security headers for HTTP responses
- Role-based access control

## Frontend Integration

The frontend integration includes:

- Login and registration forms
- User profile management
- Session management interface
- Role-based UI components

## Testing

The authentication system can be tested using:

- Unit tests for core authentication functions
- Integration tests for API endpoints
- End-to-end tests for the complete authentication flow

## Configuration

The authentication system uses the following environment variables:

- `JWT_SECRET_KEY`: Secret key for JWT token signing
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`: Access token expiration time in minutes
- `JWT_REFRESH_TOKEN_EXPIRE_DAYS`: Refresh token expiration time in days

## Next Steps

1. Apply the database migrations to create the necessary tables
2. Test the authentication flow end-to-end
3. Implement rate limiting for login attempts
4. Add two-factor authentication
5. Implement password reset functionality
6. Add email verification for new users
7. Enhance session management with device recognition
8. Implement audit logging for security events
