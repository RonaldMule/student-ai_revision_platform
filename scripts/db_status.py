#!/usr/bin/env python
"""
Simple script to check database status
"""

import os
import psycopg2
import psycopg2.extras
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def main():
    """Check database status"""
    try:
        # Connect directly to database
        conn = psycopg2.connect(
            dbname="smart_learn_uganda",
            user="postgres",
            password="postgres",
            host="localhost"
        )
        
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # Check total chunks
            cur.execute("SELECT COUNT(*) FROM text_chunks")
            total_chunks = cur.fetchone()[0]
            print(f"Total chunks in database: {total_chunks}")
            
            # Check chunks per document
            cur.execute("""
                SELECT d.id, d.filename, COUNT(tc.id) as chunk_count
                FROM documents d
                LEFT JOIN text_chunks tc ON d.id = tc.document_id
                GROUP BY d.id, d.filename
                ORDER BY d.id
            """)
            print("\nChunks per document:")
            for row in cur.fetchall():
                print(f"Document ID {row['id']}: {row['filename']} - {row['chunk_count']} chunks")
            
            # Check FAISS ID range
            cur.execute("SELECT MIN(faiss_id), MAX(faiss_id) FROM text_chunks")
            min_id, max_id = cur.fetchone()
            print(f"\nFAISS ID range: {min_id} to {max_id}")
            
            # Check for duplicate FAISS IDs
            cur.execute("""
                SELECT faiss_id, COUNT(*) 
                FROM text_chunks 
                GROUP BY faiss_id 
                HAVING COUNT(*) > 1
            """)
            duplicates = cur.fetchall()
            if duplicates:
                print(f"\nFound {len(duplicates)} duplicate FAISS IDs:")
                for row in duplicates:
                    print(f"FAISS ID {row[0]} appears {row[1]} times")
            else:
                print("\nNo duplicate FAISS IDs found")
                
    except Exception as e:
        print(f"Error checking database: {e}")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    main()
