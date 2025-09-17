from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

class ContentSecurityPolicyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Set Content Security Policy header
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "img-src 'self' data: https://fastapi.tiangolo.com; "
            "font-src 'self' https://fonts.gstatic.com;"
            "connect-src 'self' http://localhost:8000;"
        )
        
        # Add CSP header to response
        response.headers["Content-Security-Policy"] = csp_policy
        return response

def add_csp_middleware(app):
    app.add_middleware(ContentSecurityPolicyMiddleware)
