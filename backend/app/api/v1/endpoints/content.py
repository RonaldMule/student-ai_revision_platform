import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,  # Add Request
    UploadFile,
    status,
)
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app import crud, schemas
from app.db import models
from app.api import deps
from app.core.config import settings
from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.schemas.content import (
    Content,
    ContentChunk,
    ContentCreate,
    ContentStatus,
    ContentType,
    ContentUpdate,
    FileUploadResponse,
)
from app.utils.file_processors import process_uploaded_file

router = APIRouter()
logger = logging.getLogger(__name__)

# Ensure upload directory exists
UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/upload/", response_model=schemas.FileUploadResponse)
async def upload_file(
    *,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """
    Upload a file for processing.

    Supported file types: PDF, TXT, MD
    """
    # Manually parse the form to set a higher max part size
    try:
        form_data = await request.form(max_part_size=settings.MAX_UPLOAD_SIZE)
        file: Optional[UploadFile] = form_data.get("file")
        title: Optional[str] = form_data.get("title")
        description: Optional[str] = form_data.get("description")
        content_type_str: str = form_data.get("content_type", "pdf")
        subject_id_str: Optional[str] = form_data.get("subject_id")
        topic_ids_str: List[str] = form_data.getlist("topic_ids")
        is_public_str: str = form_data.get("is_public", "false").lower()

        if not file or not title:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Missing 'file' or 'title' in form data.")
        if not isinstance(file, UploadFile):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="'file' part is not a valid file upload.")

        # Process and validate form fields
        content_type = ContentType(content_type_str)
        subject_id = uuid.UUID(subject_id_str) if subject_id_str else None
        topic_ids = [uuid.UUID(tid) for tid in topic_ids_str]
        is_public = is_public_str in ("true", "1", "t", "on")

    except Exception as e:
        logger.error(f"Error parsing multipart form: {e}", exc_info=True)
        # This can happen if max_part_size is exceeded, which Starlette raises as an error
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size is too large. Limit is {settings.MAX_UPLOAD_SIZE // 1024 // 1024}MB."
        )

    # Validate file size (redundant check, but good practice)
    if file.size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE/1024/1024}MB",
        )
    
    # Generate a unique filename
    file_ext = Path(file.filename).suffix.lower()
    file_uuid = uuid.uuid4()
    filename = f"{file_uuid}{file_ext}"
    file_path = UPLOAD_DIR / filename
    
    try:
        # Save the uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Create content record in the database
        content_in = ContentCreate(
            title=title,
            description=description,
            content_type=content_type,
            subject_id=subject_id,
            topic_ids=topic_ids,
            is_public=is_public,
            metadata={
                "original_filename": file.filename,
                "content_type": file.content_type,
                "file_size": file.size,
            },
        )
        
        db_content = crud.content.create_with_owner(
            db=db, 
            obj_in=content_in, 
            owner_id=current_user.id
        )
        
        # Update content with file info
        db_content = crud.content.update(
            db=db,
            db_obj=db_content,
            obj_in={
                "file_path": str(file_path),
                "file_name": file.filename,
                "file_size": file.size,
                "mime_type": file.content_type,
            },
        )
        
        # Schedule background task for processing
        background_tasks.add_task(
            process_uploaded_file,
            content_id=db_content.id,
            file_path=file_path,
            content_type=content_type,
            db=db
        )
        
        return FileUploadResponse(
            content_id=db_content.id,
            filename=file.filename,
            content_type=file.content_type or "application/octet-stream",
            size=file.size,
            status=db_content.status.value,
            message="File uploaded and queued for processing",
        )
        
    except Exception as e:
        # Clean up the file if there was an error
        if file_path.exists():
            file_path.unlink()
        
        logger.error(f"Error uploading file: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing file upload",
        )

@router.get("/{content_id}", response_model=Content)
def get_content(
    content_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """
    Get content by ID.
    """
    content = crud.content.get(db, id=content_id)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )
    
    # Check permissions
    if not content.is_public and content.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to access this content",
        )
    
    return content

@router.get("/", response_model=List[Content])
def list_contents(
    skip: int = 0,
    limit: int = 100,
    content_type: Optional[ContentType] = None,
    subject_id: Optional[uuid.UUID] = None,
    topic_id: Optional[uuid.UUID] = None,
    is_public: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """
    List contents with optional filtering.
    """
    # If not searching public content, only show user's own content
    owner_id = None if is_public else current_user.id
    
    return crud.content.search(
        db=db,
        query=search or "",
        owner_id=owner_id,
        content_types=[content_type] if content_type else None,
        subject_id=subject_id,
        topic_ids=[topic_id] if topic_id else None,
        is_public=is_public,
        skip=skip,
        limit=limit,
    )

@router.put("/{content_id}", response_model=Content)
def update_content(
    content_id: uuid.UUID,
    content_in: ContentUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """
    Update content metadata.
    """
    content = crud.content.get(db, id=content_id)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )
    
    # Check permissions
    if content.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to update this content",
        )
    
    return crud.content.update(db, db_obj=content, obj_in=content_in)

@router.delete("/{content_id}", response_model=Content)
def delete_content(
    content_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """
    Delete content.
    """
    content = crud.content.get(db, id=content_id)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )
    
    # Check permissions
    if content.owner_id != current_user.id and not crud.user.is_admin(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to delete this content",
        )
    
    # Delete the file if it exists
    if content.file_path and os.path.exists(content.file_path):
        try:
            os.remove(content.file_path)
        except Exception as e:
            logger.error(f"Error deleting file {content.file_path}: {str(e)}")
    
    return crud.content.remove(db, id=content_id)

@router.get("/{content_id}/chunks/", response_model=List[ContentChunk])
def get_content_chunks(
    content_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """
    Get chunks for a content item.
    """
    # Verify content exists and user has access
    content = crud.content.get(db, id=content_id)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )
    
    if not content.is_public and content.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to access this content",
        )
    
    return crud.content.get_chunks(
        db=db,
        content_id=content_id,
        skip=skip,
        limit=limit,
    )
