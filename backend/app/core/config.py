import os
from pydantic_settings import BaseSettings
from pydantic import PostgresDsn
from typing import Optional, Dict, Any, List

class Settings(BaseSettings):
    # API Configuration
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "AI Revision Platform"
    
    # Security
    SECRET_KEY: str = "your-secret-key-here"  # Change this in production
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    ALGORITHM: str = "HS256"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"]
    
    # Database configuration
    DATABASE_URL: str

    # For compatibility with other parts of the template that might use this
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return self.DATABASE_URL
    
    # File Uploads
    UPLOAD_DIR: str = "/app/uploads"
    MAX_UPLOAD_SIZE: int = 20 * 1024 * 1024  # 20 MB

    # Application
    DEBUG: bool = True

    # Language Model
    LLM_MODEL: str = "gpt-3.5-turbo"
    OPENAI_API_KEY: str
    
    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), '.env')
        case_sensitive = True

settings = Settings()
