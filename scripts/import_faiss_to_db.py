#!/usr/bin/env python
"""
Script to import FAISS vectors and their metadata into the PostgreSQL database.
This script will:
1. Load the FAISS index
2. Extract the vectors and their IDs
3. Process PDF files to get chunk content
4. Insert the chunks into the database
"""

import os
import sys
import logging
import time
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.append(str(Path(__file__).parent.parent))

from core.vector_store import get_vector_store
from core.database import add_document_record, add_text_chunks_batch, get_db_connection, release_db_connection
from core.pdf_processor import extract_text_from_pdf
from api.upload import chunk_text, ChunkingConfig
import psycopg2
import psycopg2.extras
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_document_metadata():
    """Get document metadata from the database"""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT id, filename, file_hash FROM documents")
            return {row['file_hash']: {'id': row['id'], 'filename': row['filename']} for row in cur.fetchall()}
    except Exception as e:
        logger.error(f"Error getting document metadata: {e}")
        return {}
    finally:
        if conn:
            release_db_connection(conn)

def clean_text(text):
    """Clean text by removing NUL characters and other problematic characters"""
    if not text:
        return ""
    # Remove NUL characters
    cleaned = text.replace('\x00', '')
    # Replace other potentially problematic characters
    cleaned = cleaned.replace('\r', '\n')
    return cleaned

def process_pdf_file(pdf_path, doc_id):
    """Process a PDF file and return chunks with content"""
    logger.info(f"Processing PDF file: {pdf_path}")
    
    # Extract text from PDF
    start_time = time.time()
    extracted_text = extract_text_from_pdf(str(pdf_path))  # Ensure path is a string
    logger.info(f"Text extraction took {time.time() - start_time:.2f}s")
    
    if not extracted_text:
        logger.error(f"Failed to extract text from {pdf_path}")
        return []
    
    # Clean the extracted text
    extracted_text = clean_text(extracted_text)
    
    # Chunk the text - the extracted_text is a single string, not a list of pages
    # Split by page markers
    start_time = time.time()
    pages = extracted_text.split("--- Page End ---")
    all_chunks = []
    
    for page_num, page_text in enumerate(pages):
        if not page_text.strip():
            continue
        chunks = chunk_text(page_text, page_num + 1)
        all_chunks.extend(chunks)
        
    logger.info(f"Text chunking took {time.time() - start_time:.2f}s")
    logger.info(f"Created {len(all_chunks)} chunks from PDF")
    
    # Prepare chunk data for database insertion
    chunk_data_list = []
    for i, (text, metadata) in enumerate(all_chunks):
        chunk_data_list.append({
            'document_id': doc_id,
            'chunk_index': i,
            'content': text,
            'faiss_id': i  # This will be replaced with actual FAISS IDs
        })
    
    return chunk_data_list

def get_pdf_files():
    """Get all PDF files in the uploads directory"""
    upload_dir = Path("data/uploads")
    if not upload_dir.exists():
        logger.error(f"Upload directory {upload_dir} does not exist")
        return []
    
    return list(upload_dir.glob("*.pdf"))

def compute_file_hash(file_path):
    """Compute SHA-256 hash of a file"""
    try:
        with open(file_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()
        return file_hash
    except Exception as e:
        logger.error(f"Error computing hash for {file_path}: {e}")
        return None

def get_next_faiss_id():
    """Get the next available FAISS ID from the database"""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Get the maximum FAISS ID from the database
            cur.execute("SELECT COALESCE(MAX(faiss_id), -1) FROM text_chunks")
            max_id = cur.fetchone()[0]
            return max_id + 1
    except Exception as e:
        logger.error(f"Error getting next FAISS ID: {e}")
        return 10000  # Fallback to a high number if we can't get the max ID
    finally:
        if conn:
            release_db_connection(conn)

def process_pdfs_and_insert_chunks():
    """Process PDF files and insert chunks into the database"""
    # Get FAISS vector store
    vector_store = get_vector_store()
    total_vectors = vector_store.index.ntotal
    logger.info(f"FAISS index has {total_vectors} vectors")
    
    # Get document metadata from database
    doc_hash_map = get_document_metadata()
    logger.info(f"Found {len(doc_hash_map)} documents in database")
    
    # Get PDF files
    pdf_files = get_pdf_files()
    logger.info(f"Found {len(pdf_files)} PDF files in uploads directory")
    
    # Get the next available FAISS ID
    next_faiss_id = get_next_faiss_id()
    logger.info(f"Next available FAISS ID: {next_faiss_id}")
    
    total_chunks_inserted = 0
    
    for pdf_path in pdf_files:
        # Compute file hash
        file_hash = compute_file_hash(pdf_path)
        if not file_hash:
            continue
            
        # Check if document exists in database
        if file_hash in doc_hash_map:
            doc_id = doc_hash_map[file_hash]['id']
            filename = doc_hash_map[file_hash]['filename']
            logger.info(f"Found document in database: {filename} (ID: {doc_id})")
            
            # Check if this document already has chunks in the database
            conn = None
            try:
                conn = get_db_connection()
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM text_chunks WHERE document_id = %s", (doc_id,))
                    chunk_count = cur.fetchone()[0]
                    if chunk_count > 0:
                        logger.info(f"Document {filename} already has {chunk_count} chunks in database. Skipping.")
                        continue
            except Exception as e:
                logger.error(f"Error checking existing chunks: {e}")
            finally:
                if conn:
                    release_db_connection(conn)
        else:
            # Insert new document record
            filename = pdf_path.name
            # Create metadata dictionary for the document
            metadata = {
                'file_path': str(pdf_path),
                'file_hash': file_hash,
                'source': 'import_script',
                'upload_time': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            doc_id = add_document_record(filename, metadata)
            logger.info(f"Added new document record: {filename} (ID: {doc_id})")
        
        # Process PDF file
        chunk_data_list = process_pdf_file(pdf_path, doc_id)
        
        if not chunk_data_list:
            logger.warning(f"No chunks created for {filename}")
            continue
        
        # Assign unique FAISS IDs to chunks
        for i, chunk_data in enumerate(chunk_data_list):
            chunk_data['faiss_id'] = next_faiss_id + i
        
        # Update the next available FAISS ID
        next_faiss_id += len(chunk_data_list)
        
        # Insert chunks into database
        logger.info(f"Inserting {len(chunk_data_list)} chunks for {filename}")
        result = add_text_chunks_batch(chunk_data_list)
        logger.info(f"Insertion result: {result}")
        
        total_chunks_inserted += result['inserted']
    
    return total_chunks_inserted

def check_database_status():
    """Check the status of the database and print information"""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # Check total chunks
            cur.execute("SELECT COUNT(*) FROM text_chunks")
            total_chunks = cur.fetchone()[0]
            logger.info(f"Total chunks in database: {total_chunks}")
            
            # Check chunks per document
            cur.execute("SELECT document_id, COUNT(*) FROM text_chunks GROUP BY document_id ORDER BY document_id")
            logger.info("Chunks per document:")
            for row in cur.fetchall():
                logger.info(f"Document ID {row[0]}: {row[1]} chunks")
                
            # Check document info
            cur.execute("SELECT id, filename FROM documents ORDER BY id")
            logger.info("Documents in database:")
            for row in cur.fetchall():
                logger.info(f"Document ID {row[0]}: {row[1]}")
                
            # Check FAISS ID range
            cur.execute("SELECT MIN(faiss_id), MAX(faiss_id) FROM text_chunks")
            min_id, max_id = cur.fetchone()
            logger.info(f"FAISS ID range: {min_id} to {max_id}")
    except Exception as e:
        logger.error(f"Error checking database: {e}")
    finally:
        if conn:
            release_db_connection(conn)

def main():
    """Main function to import FAISS data to database"""
    start_time = time.time()
    logger.info("Starting PDF processing and database import")
    
    # Process PDFs and insert chunks
    chunks_inserted = process_pdfs_and_insert_chunks()
    
    # Log results
    elapsed_time = time.time() - start_time
    logger.info(f"Import complete: {chunks_inserted} chunks inserted in {elapsed_time:.2f}s")
    
    # Check database status
    check_database_status()

if __name__ == "__main__":
    main()
