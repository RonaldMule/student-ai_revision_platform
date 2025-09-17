from datetime import datetime
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.config import settings

router = APIRouter()

@router.get("/health", status_code=200)
async def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Health check endpoint that verifies the API is running and can connect to the database.
    """
    try:
        # Test database connection
        db.execute("SELECT 1")
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
            "database": "connected",
            "version": settings.PROJECT_VERSION,
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e),
                "environment": settings.ENVIRONMENT,
                "debug": settings.DEBUG,
                "database": "disconnected",
                "version": settings.PROJECT_VERSION,
            }
        )
