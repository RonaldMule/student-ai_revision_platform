#!/usr/bin/env python
"""
Script to check the contents of the database
"""

import psycopg2
import sys
import os
from pathlib import Path

def check_database():
    """Check the contents of the database"""
    conn = None
    try:
        # Get database URL from environment variable
        database_url = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/smart_learn_uganda')
        print(f"Connecting to database: {database_url}")
        conn = psycopg2.connect(database_url)
        
        with conn.cursor() as cur:
            # Check total chunks
            cur.execute("SELECT COUNT(*) FROM text_chunks")
            total_chunks = cur.fetchone()[0]
            print(f"Total chunks in database: {total_chunks}")
            
            # Check chunks per document
            cur.execute("SELECT document_id, COUNT(*) FROM text_chunks GROUP BY document_id ORDER BY document_id")
            print("\nChunks per document:")
            for row in cur.fetchall():
                print(f"Document ID {row[0]}: {row[1]} chunks")
                
            # Check document info
            cur.execute("SELECT id, filename FROM documents ORDER BY id")
            print("\nDocuments in database:")
            for row in cur.fetchall():
                print(f"Document ID {row[0]}: {row[1]}")
                
    except Exception as e:
        print(f"Error checking database: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    check_database()
