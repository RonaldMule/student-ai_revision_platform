from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
import hashlib
import os
import shutil
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from utils.config import UPLOAD_FOLDER
from core.database import add_document_record, update_document_status, add_text_chunks_batch, get_document_by_hash, insert_document_with_hash
from core.pdf_processor import extract_text_from_pdf
from core.embedding import get_text_embeddings_batch
from core.vector_store import get_vector_store

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

@dataclass
class ChunkMetadata:
    """Metadata for a text chunk."""
    page_num: int
    position: int  # Position within page
    word_count: int
    source_type: str = "pdf"  # For future support of other document types

class ChunkingConfig:
    """Configuration for text chunking."""
    MIN_CHUNK_WORDS = 20
    MAX_CHUNK_WORDS = 500
    OVERLAP_WORDS = 50
    SENTENCE_ENDINGS = {'.', '!', '?'}
    PARAGRAPH_MARKERS = {'\n\n', '\r\n\r\n', '--- Page End ---'}

def chunk_text(
    text: str,
    page_num: int = 1,
    config: ChunkingConfig = ChunkingConfig()
) -> List[Tuple[str, ChunkMetadata]]:
    """
    Enhanced text chunking with metadata tracking and smart boundary detection.
    
    Args:
        text: Text to chunk
        page_num: Page number for metadata
        config: Chunking configuration
        
    Returns:
        List of tuples (chunk_text, chunk_metadata)
    """
    if not text.strip():
        return []

    # Split into paragraphs first
    paragraphs = []
    current_text = text
    for marker in config.PARAGRAPH_MARKERS:
        if marker in current_text:
            parts = current_text.split(marker)
            paragraphs.extend(p.strip() for p in parts if p.strip())
            break
    if not paragraphs:
        paragraphs = [current_text]

    chunks = []
    position = 0
    
    for para in paragraphs:
        words = para.split()
        if not words:
            continue
            
        # For long paragraphs, split by sentences
        if len(words) > config.MAX_CHUNK_WORDS:
            sentences = []
            current_sentence = []
            
            for word in words:
                current_sentence.append(word)
                if any(word.endswith(end) for end in config.SENTENCE_ENDINGS):
                    sentences.append(' '.join(current_sentence))
                    current_sentence = []
            if current_sentence:
                sentences.append(' '.join(current_sentence))
                
            # Combine sentences into chunks
            current_chunk = []
            current_word_count = 0
            
            for sentence in sentences:
                sentence_words = sentence.split()
                if current_word_count + len(sentence_words) <= config.MAX_CHUNK_WORDS:
                    current_chunk.append(sentence)
                    current_word_count += len(sentence_words)
                else:
                    if current_chunk:
                        chunk_text = ' '.join(current_chunk)
                        chunks.append((
                            chunk_text,
                            ChunkMetadata(
                                page_num=page_num,
                                position=position,
                                word_count=current_word_count
                            )
                        ))
                        position += 1
                        
                        # Handle overlap
                        overlap_point = max(0, len(current_chunk) - 2)
                        current_chunk = current_chunk[overlap_point:] + [sentence]
                        current_word_count = sum(len(c.split()) for c in current_chunk)
                    else:
                        # Handle very long sentences
                        chunks.append((
                            sentence,
                            ChunkMetadata(
                                page_num=page_num,
                                position=position,
                                word_count=len(sentence_words)
                            )
                        ))
                        position += 1
                        
            if current_chunk:
                chunk_text = ' '.join(current_chunk)
                chunks.append((
                    chunk_text,
                    ChunkMetadata(
                        page_num=page_num,
                        position=position,
                        word_count=sum(len(c.split()) for c in current_chunk)
                    )
                ))
                position += 1
                
        elif len(words) >= config.MIN_CHUNK_WORDS:
            # Add paragraph as a single chunk
            chunks.append((
                para,
                ChunkMetadata(
                    page_num=page_num,
                    position=position,
                    word_count=len(words)
                )
            ))
            position += 1

    return chunks

async def process_chunk_batch(
    chunks: List[Tuple[str, ChunkMetadata]],
    doc_id: int,
    batch_num: int,
    total_batches: int
) -> Optional[List[Dict]]:
    """Process a batch of chunks with embeddings and FAISS IDs."""
    logger.info(f"Processing chunk batch {batch_num}/{total_batches} for doc_id {doc_id} with {len(chunks)} chunks")
    try:
        texts = [chunk[0] for chunk in chunks]
        metadata = [chunk[1] for chunk in chunks]
        
        # Generate embeddings
        embeddings = get_text_embeddings_batch(texts)
        logger.info(f"Embeddings generated for batch {batch_num}/{total_batches} of doc_id {doc_id}: {embeddings is not None}, count: {len(embeddings) if embeddings else 0}")
        if not embeddings or len(embeddings) != len(texts):
            logger.error(f"Embedding generation failed for batch {batch_num}/{total_batches} of doc_id {doc_id}")
            return None
            
        # Add to FAISS and get IDs
        vector_store = get_vector_store()
        faiss_ids = vector_store.add_embeddings(embeddings)
        logger.info(f"FAISS IDs for batch {batch_num}/{total_batches} of doc_id {doc_id}: {faiss_ids}")
        if not faiss_ids:
            logger.error(f"FAISS indexing failed for batch {batch_num}/{total_batches} of doc_id {doc_id}")
            return None
            
        # Prepare chunk data
        chunk_data = []
        for i, (text, meta) in enumerate(chunks):
            chunk_data.append({
                'document_id': doc_id,  # Changed from 'doc_id' to match database function
                'content': text,        # Changed from 'chunk_text' to match database function
                'faiss_id': faiss_ids[i],
                'chunk_index': meta.position,  # Changed from 'position' to match database function
                'page_num': meta.page_num,
                'word_count': meta.word_count,
                'metadata': {'source_type': meta.source_type}
            })
            
        logger.info(f"Returning chunk_data for batch {batch_num}/{total_batches} of doc_id {doc_id}: {len(chunk_data)} chunks")
        return chunk_data
        
    except Exception as e:
        logger.error(f"Error processing chunk batch {batch_num}/{total_batches} for doc_id {doc_id}: {e}", exc_info=True)
        return None

async def process_pdf_file(doc_id: int, filepath: str, filename: str):
    """Enhanced PDF processing with parallel chunk processing and better error handling."""
    logger.info(f"Starting processing for doc_id: {doc_id}, file: {filename}")
    start_time = datetime.now()
    
    try:
        # 1. Extract text with page tracking
        extracted_text = extract_text_from_pdf(filepath)
        if not extracted_text:
            logger.error(f"Failed to extract text from {filename} (doc_id: {doc_id})")
            update_document_status(doc_id, "extraction_failed")
            return
            
        extraction_time = datetime.now()
        logger.info(f"Text extraction took {(extraction_time - start_time).total_seconds():.2f}s")

        # 2. Chunk text with metadata
        all_chunks = chunk_text(extracted_text)
        if not all_chunks:
            logger.error(f"Failed to chunk text for {filename} (doc_id: {doc_id})")
            update_document_status(doc_id, "chunking_failed")
            return
            
        chunking_time = datetime.now()
        logger.info(f"Text chunking took {(chunking_time - extraction_time).total_seconds():.2f}s")
        
        # 3. Process chunks in parallel batches
        BATCH_SIZE = 50  # Adjust based on memory and performance requirements
        chunk_batches = [
            all_chunks[i:i + BATCH_SIZE]
            for i in range(0, len(all_chunks), BATCH_SIZE)
        ]
        
        total_batches = len(chunk_batches)
        tasks = []
        for i, batch in enumerate(chunk_batches):
            task = process_chunk_batch(batch, doc_id, i + 1, total_batches)
            tasks.append(task)
            
        # Process batches with timeouts and better error handling
        logger.info(f"Starting batch processing with {len(tasks)} tasks")
        chunk_data_batches = []
        
        # Process each batch with a timeout
        for i, task in enumerate(tasks):
            try:
                logger.info(f"Processing batch {i+1}/{len(tasks)}")
                # Set a timeout of 60 seconds per batch
                batch_result = await asyncio.wait_for(task, timeout=60.0)
                logger.info(f"Batch {i+1}/{len(tasks)} completed: {batch_result is not None}")
                if batch_result is not None:
                    chunk_data_batches.append(batch_result)
                    logger.info(f"Batch {i+1}/{len(tasks)} added {len(batch_result)} chunks")
                else:
                    logger.error(f"Batch {i+1}/{len(tasks)} returned None")
            except asyncio.TimeoutError:
                logger.error(f"Timeout processing batch {i+1}/{len(tasks)}")
                update_document_status(doc_id, "batch_timeout")
                continue
            except Exception as e:
                logger.error(f"Error processing batch {i+1}/{len(tasks)}: {e}", exc_info=True)
                continue
        
        logger.info(f"Batch processing complete. Collected {len(chunk_data_batches)} valid batches")
        if not chunk_data_batches:
            logger.error(f"All chunk processing batches failed for {filename} (doc_id: {doc_id})")
            update_document_status(doc_id, "processing_failed")
            return
            
        logger.info(f"Total chunks collected: {sum(len(batch) for batch in chunk_data_batches)}")
        if not chunk_data_batches:
            logger.error(f"All chunk processing batches failed for {filename} (doc_id: {doc_id})")
            update_document_status(doc_id, "processing_failed")
            return
            
        processing_time = datetime.now()
        logger.info(f"Chunk processing took {(processing_time - chunking_time).total_seconds():.2f}s")
        
        # 4. Store chunks in database
        logger.info("=== STARTING DATABASE INSERTION PHASE ===")
        total_chunks = sum(len(batch) for batch in chunk_data_batches)
        logger.info(f"Preparing to insert total of {total_chunks} chunks across {len(chunk_data_batches)} batches")
        stored_chunks = 0
        
        for batch_idx, batch in enumerate(chunk_data_batches):
            logger.info(f"Processing batch {batch_idx+1}/{len(chunk_data_batches)} for database insertion")
            if not batch:
                logger.error(f"No chunks to insert for doc_id {doc_id} in batch {batch_idx+1}")
                update_document_status(doc_id, "no_chunks")
                return
                
            # Log the first chunk structure to verify it's correct
            logger.info(f"First chunk in batch {batch_idx+1}: {batch[0]}")
                
            try:
                logger.info(f"Calling add_text_chunks_batch with {len(batch)} chunks for doc_id {doc_id}")
                result = add_text_chunks_batch(batch)
                logger.info(f"Database insertion result: {result}")
                stored_chunks += result.get('inserted', 0)
                logger.info(f"Running total of stored chunks: {stored_chunks}/{total_chunks}")
                update_document_status(doc_id, "indexed")
            except Exception as e:
                logger.error(f"Chunk insertion failed for doc_id {doc_id}: {e}", exc_info=True)
                update_document_status(doc_id, "insertion_failed")
                return

        storage_time = datetime.now()
        logger.info(f"Database storage took {(storage_time - processing_time).total_seconds():.2f}s")
        
        # 5. Update final status
        if stored_chunks < total_chunks:
            logger.warning(
                f"Only {stored_chunks}/{total_chunks} chunks were stored for {filename} "
                f"(doc_id: {doc_id})"
            )
            update_document_status(doc_id, "partially_indexed")
        else:
            update_document_status(doc_id, "indexed")
            
        total_time = datetime.now()
        logger.info(
            f"Successfully processed {filename} (doc_id: {doc_id}) in "
            f"{(total_time - start_time).total_seconds():.2f}s"
        )

    except Exception as e:
        logger.error(f"Error processing {filename} (doc_id: {doc_id}): {e}", exc_info=True)
        update_document_status(doc_id, "processing_failed")
        
    finally:
        # Keep files for debugging during development
        pass

@router.post("/upload", tags=["Documents"], status_code=202)
async def upload_pdf_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    # Compute file hash for duplicate detection
    contents = await file.read()
    file_hash = hashlib.sha256(contents).hexdigest()
    existing_doc = get_document_by_hash(file_hash)
    if existing_doc:
        raise HTTPException(status_code=409, detail="Duplicate file detected. This document has already been uploaded.")
    # Rewind file pointer for further processing
    file.file.seek(0)
    
    """Receives a PDF file, saves it, and queues it for processing and indexing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDFs are allowed")

    # Ensure upload folder exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    # Sanitize filename and generate unique path
    base_name = os.path.splitext(os.path.basename(file.filename))[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{base_name}_{timestamp}.pdf"
    filepath = os.path.join(UPLOAD_FOLDER, safe_filename)

    # Save the uploaded file
    try:
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"File '{safe_filename}' saved to '{filepath}'")
    except Exception as e:
        logger.error(f"Error saving file {safe_filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Could not save file: {e}")
    finally:
        file.file.close()

    # Insert document record with hash
    doc_id = insert_document_with_hash(
        filename=safe_filename,
        file_hash=file_hash,
        metadata={
            "source": "upload",
            "original_filename": file.filename,
            "upload_time": timestamp
        }
    )
    
    if doc_id is None:
        if os.path.exists(filepath):
            os.remove(filepath)
        raise HTTPException(status_code=500, detail="Could not create document record")

    # Queue processing
    background_tasks.add_task(process_pdf_file, doc_id, filepath, safe_filename)
    
    return {
        "message": "File uploaded successfully and queued for processing",
        "document_id": doc_id,
        "filename": safe_filename,
        "status": "processing"
    }
