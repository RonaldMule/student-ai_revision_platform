import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Database Configuration with Docker Compose defaults
DB_NAME = os.getenv("POSTGRES_DB", os.getenv("DB_NAME", "ai_revision"))
DB_USER = os.getenv("POSTGRES_USER", os.getenv("DB_USER", "postgres"))
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", os.getenv("DB_PASSWORD", "postgres"))
DB_HOST = os.getenv("DB_HOST", "postgres")  # 'postgres' is the service name in docker-compose
DB_PORT = os.getenv("DB_PORT", "5432")

# Connection string for SQLAlchemy
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Other configurations can be added here later
UPLOAD_FOLDER = "data/uploads"
FAISS_INDEX_PATH = "data/faiss_index/vector.index"

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
