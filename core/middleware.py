"""
Middleware for the AI Revision Platform.
Handles authentication, request logging, and security headers.
"""

import time
import logging
from typing import Callable, Dict, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from core.database import get_db_connection, release_db_connection

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for logging all requests with timing information.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Get client IP, handling proxy forwarding
        client_ip = request.client.host if request.client else "unknown"
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
            
        # Log request start
        logger.info(f"Request started: {request.method} {request.url.path} from {client_ip}")
        
        # Process the request
        try:
            response = await call_next(request)
            
            # Calculate and log request duration
            process_time = time.time() - start_time
            logger.info(
                f"Request completed: {request.method} {request.url.path} "
                f"- Status: {response.status_code} - Duration: {process_time:.3f}s"
            )
            
            # Add timing header
            response.headers["X-Process-Time"] = str(process_time)
            return response
            
        except Exception as e:
            # Log exceptions
            process_time = time.time() - start_time
            logger.error(
                f"Request failed: {request.method} {request.url.path} "
                f"- Error: {str(e)} - Duration: {process_time:.3f}s"
            )
            raise
            
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware for adding security headers to all responses.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;"
        
        return response
        
class SessionTrackingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for tracking user sessions and updating last active time.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Process the request first
        response = await call_next(request)
        
        # Check if this is an authenticated request with a session ID
        auth_header = request.headers.get("Authorization")
        session_id = request.cookies.get("session_id")
        
        if auth_header and session_id and auth_header.startswith("Bearer "):
            # This is an authenticated request with a session
            # Update the last_active_at timestamp in the database
            conn = None
            try:
                conn = get_db_connection()
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE user_sessions SET last_active_at = NOW() WHERE session_id = %s AND is_active = TRUE",
                        (session_id,)
                    )
                    conn.commit()
            except Exception as e:
                logger.error(f"Error updating session activity: {str(e)}")
                if conn:
                    conn.rollback()
            finally:
                if conn:
                    release_db_connection(conn)
                    
        return response

def register_middleware(app: ASGIApp) -> None:
    """
    Register all middleware with the FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    # Order matters - the first middleware added is the outermost (executes first on request, last on response)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SessionTrackingMiddleware)
    
    logger.info("All middleware registered successfully")
