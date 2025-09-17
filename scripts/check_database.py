#!/usr/bin/env python
"""
Script to check database status without running the import process
"""

import sys
import logging
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.append(str(Path(__file__).parent.parent))

from core.database import get_db_connection, release_db_connection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)
logger = logging.getLogger(__name__)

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
            
            # Check for duplicate FAISS IDs
            cur.execute("""
                SELECT faiss_id, COUNT(*) 
                FROM text_chunks 
                GROUP BY faiss_id 
                HAVING COUNT(*) > 1
            """)
            duplicates = cur.fetchall()
            if duplicates:
                logger.warning(f"Found {len(duplicates)} duplicate FAISS IDs:")
                for row in duplicates:
                    logger.warning(f"FAISS ID {row[0]} appears {row[1]} times")
            else:
                logger.info("No duplicate FAISS IDs found")
                
    except Exception as e:
        logger.error(f"Error checking database: {e}")
    finally:
        if conn:
            release_db_connection(conn)

if __name__ == "__main__":
    check_database_status()
