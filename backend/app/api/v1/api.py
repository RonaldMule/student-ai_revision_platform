from fastapi import APIRouter

from app.api.v1.endpoints import auth, users, content, health, quizzes, search, taxonomy

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(content.router, prefix="/content", tags=["content"])
api_router.include_router(health.router, tags=["health"])
api_router.include_router(quizzes.router, prefix="/quizzes", tags=["quizzes"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(taxonomy.router, prefix="/taxonomy", tags=["taxonomy"])
