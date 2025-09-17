from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.content_length import ContentLengthLimitMiddleware
import logging
from app.api.v1.api import api_router
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Add middleware to limit request body size
app.add_middleware(ContentLengthLimitMiddleware, max_content_length=100 * 1024 * 1024)  # 100 MB

# Set all CORS enabled origins
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=3600, # Add max_age for preflight requests
    )


app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
def read_root():
    logger.info("Root endpoint was hit")
    return {"message": "Welcome to the AI Revision Platform API"}
