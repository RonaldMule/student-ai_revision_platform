import logging
import os
import sys
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from contextlib import asynccontextmanager
from core.database import init_connection_pool, close_connection_pool, initialize_database
from core.vector_store import get_vector_store  # Import singleton getter
from core.llm_service import get_llm_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    logger.info("Application startup...")
    
    try:
        # Initialize database connection pool
        logger.info("Initializing database connection pool...")
        init_connection_pool()
        
        # Initialize database schema
        logger.info("Initializing database schema...")
        initialize_database()
        
        # Ensure vector store index is loaded
        vs = get_vector_store()
        logger.info(f"FAISS index loaded with {vs.index.ntotal} vectors.")
        
        # Initialize LLM service
        try:
            llm = get_llm_service()
            logger.info("LLM service initialized successfully.")
        except Exception as e:
            logger.warning(f"LLM service initialization warning: {str(e)}")
            logger.warning("Some features may not be available.")
            
        logger.info("Application startup complete.")
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {str(e)}")
        logger.error("Shutting down due to initialization failure")
        sys.exit(1)
    
    yield
    
    # Shutdown logic
    logger.info("Application shutdown started...")
    try:
        vs = get_vector_store()
        vs.save_index() # Save the FAISS index on shutdown
        close_connection_pool() # Close DB connections
        logger.info("Database connection pool closed.")
    except Exception as e:
        logger.error(f"Error during shutdown: {str(e)}")
    
    logger.info("Application shutdown complete.")
    logger.info("Shutdown complete.")

app = FastAPI(
    title="AI Revision Platform API",
    description="API for the AI Revision Platform with authentication and student progress tracking",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register custom middleware
from core.middleware import register_middleware
from core.csp_middleware import add_csp_middleware

# Register custom middleware
register_middleware(app)
add_csp_middleware(app)

@app.get("/")
def read_root():
    return {"message": "Welcome to the AI Revision Platform API - Now with DB init!"}

# Import API routers
from api.upload import router as upload_router 
from api.search import router as search_router
from api.qa import router as qa_router
from api.auth import router as auth_router
from api.users import router as users_router
from api.mastery import router as mastery_router

# Include routers with versioned prefix

# Mount static files directory
app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve auth interface
@app.get("/auth", include_in_schema=False)
async def serve_auth_interface():
    return FileResponse("static/auth/index.html")
app.include_router(upload_router, prefix="/api/v1", tags=["Documents"])
app.include_router(search_router, prefix="/api/v1", tags=["Search"])
app.include_router(qa_router, prefix="/api/v1", tags=["Q&A"])
app.include_router(mastery_router, prefix="/api/v1", tags=["Mastery Tracking"])
app.include_router(auth_router, tags=["Authentication"])
app.include_router(users_router, tags=["Users"])

