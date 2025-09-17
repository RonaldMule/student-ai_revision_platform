import logging
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import magic
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.db import models
from app.core.config import settings
from app.db.session import get_db
from app.schemas.content import ContentStatus, ContentType

logger = logging.getLogger(__name__)

# Configure file type detection
mime = magic.Magic(mime=True)

# Regular expressions for cleaning text
MULTIPLE_NEWLINES = re.compile(r'\n{3,}')
MULTIPLE_SPACES = re.compile(r'\s{2,}')

class FileProcessorError(Exception):
    """Base exception for file processing errors."""
    pass

def get_file_type(file_path: Path) -> str:
    """Get the MIME type of a file."""
    return mime.from_file(str(file_path))

def clean_text(text: str) -> str:
    """Clean and normalize text content."""
    if not text:
        return ""
    
    # Replace multiple newlines with two newlines
    text = MULTIPLE_NEWLINES.sub('\n\n', text)
    # Replace multiple spaces with a single space
    text = MULTIPLE_SPACES.sub(' ', text)
    # Strip leading/trailing whitespace
    return text.strip()

def extract_text_from_pdf(file_path: Path) -> Tuple[str, int]:
    """Extract text from a PDF file using PyMuPDF."""
    try:
        doc = fitz.open(file_path)
        text_parts = []
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text("text")
            text_parts.append(clean_text(text))
        
        full_text = "\n\n".join(text_parts)
        return full_text, len(doc)
    
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {str(e)}")
        raise FileProcessorError(f"Could not extract text from PDF: {str(e)}")

def extract_text_from_txt(file_path: Path) -> Tuple[str, int]:
    """Extract text from a plain text file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Count paragraphs as a rough estimate of "pages"
        paragraphs = [p for p in text.split('\n\n') if p.strip()]
        return clean_text(text), len(paragraphs) or 1
    
    except Exception as e:
        logger.error(f"Error reading text file: {str(e)}")
        raise FileProcessorError(f"Could not read text file: {str(e)}")

def convert_to_markdown(text: str, title: str = "") -> str:
    """Convert plain text to Markdown format."""
    lines = text.split('\n')
    md_lines = []
    
    if title:
        md_lines.append(f"# {title}\n")
    
    for line in lines:
        line = line.strip()
        if not line:
            md_lines.append("")
            continue
            
        # Simple heuristic for headings (lines in all caps)
        if line.isupper() and len(line) < 100 and not any(c.isdigit() for c in line):
            md_lines.append(f"## {line}")
        else:
            md_lines.append(line)
    
    return '\n'.join(md_lines)

def split_into_chunks(
    text: str, 
    max_chunk_size: int = 1000, 
    overlap: int = 100
) -> List[Dict[str, any]]:
    """Split text into overlapping chunks for processing."""
    if not text:
        return []
    
    # Split into paragraphs first
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    chunks = []
    current_chunk = []
    current_length = 0
    
    for para in paragraphs:
        para_length = len(para)
        
        # If adding this paragraph would exceed the max size (and we have content)
        if current_chunk and current_length + para_length > max_chunk_size:
            # Add the current chunk
            chunks.append({
                'text': '\n\n'.join(current_chunk),
                'word_count': sum(len(p.split()) for p in current_chunk)
            })
            
            # Start a new chunk with overlap
            overlap_paras = []
            overlap_length = 0
            
            # Add paragraphs from the end of the current chunk for overlap
            for p in reversed(current_chunk):
                if overlap_length + len(p) <= overlap:
                    overlap_paras.insert(0, p)
                    overlap_length += len(p)
                else:
                    break
            
            current_chunk = overlap_paras
            current_length = overlap_length
        
        # Add the current paragraph to the chunk
        current_chunk.append(para)
        current_length += para_length
    
    # Add the last chunk if not empty
    if current_chunk:
        chunks.append({
            'text': '\n\n'.join(current_chunk),
            'word_count': sum(len(p.split()) for p in current_chunk)
        })
    
    return chunks

def process_uploaded_file(
    content_id: str,
    file_path: Path,
    content_type: ContentType,
    db: Session
) -> None:
    """Process an uploaded file in the background."""
    from uuid import UUID
    
    try:
        # Get the content record
        content = crud.content.get(db, id=UUID(content_id))
        if not content:
            logger.error(f"Content {content_id} not found")
            return
        
        # Update status to processing
        content = crud.content.update_status(
            db,
            db_obj=content,
            status=ContentStatus.PROCESSING
        )
        
        # Process based on content type
        processed_text = ""
        page_count = 1
        
        if content_type == ContentType.PDF:
            processed_text, page_count = extract_text_from_pdf(file_path)
        elif content_type in (ContentType.TEXT, ContentType.MARKDOWN):
            processed_text, page_count = extract_text_from_txt(file_path)
            
            # Convert to markdown if needed
            if content_type == ContentType.MARKDOWN:
                processed_text = convert_to_markdown(processed_text, content.title)
        else:
            raise FileProcessorError(f"Unsupported content type: {content_type}")
        
        # Split into chunks
        chunks = split_into_chunks(processed_text)
        
        # Update content with processed data
        content = crud.content.update(
            db,
            db_obj=content,
            obj_in={
                "processed_text": processed_text,
                "page_count": page_count,
                "word_count": len(processed_text.split()),
                "status": ContentStatus.PROCESSED,
                "processed_at": datetime.utcnow(),
            },
        )
        
        # Save chunks to database
        for i, chunk in enumerate(chunks):
            crud.content.add_chunk(
                db,
                content_id=content.id,
                chunk_data={
                    "chunk_index": i,
                    "text": chunk['text'],
                    "metadata": {
                        "word_count": chunk['word_count'],
                        "char_count": len(chunk['text']),
                    },
                },
            )
        
        logger.info(f"Successfully processed content {content_id}")
        
    except FileProcessorError as e:
        logger.error(f"Error processing file {file_path}: {str(e)}")
        
        # Update status to failed
        if content:
            crud.content.update_status(
                db,
                db_obj=content,
                status=ContentStatus.FAILED,
                error_message=str(e),
            )
    
    except Exception as e:
        logger.error(f"Unexpected error processing file {file_path}: {str(e)}", exc_info=True)
        
        # Update status to failed
        if content:
            crud.content.update_status(
                db,
                db_obj=content,
                status=ContentStatus.FAILED,
                error_message=f"Unexpected error: {str(e)}",
            )
    
    finally:
        # Close the database session
        db.close()
