#!/usr/bin/env python3
"""
Apply mastery tracking migration using existing database connection
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.database import get_db_connection, release_db_connection
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def apply_mastery_migration():
    """Apply the mastery tracking migration"""
    conn = None
    try:
        conn = get_db_connection()
        
        # Read the migration file
        with open('migrations/002_mastery_tracking.sql', 'r', encoding='utf-8') as f:
            migration_sql = f.read()
        
        # Split the migration into individual statements (simple approach)
        statements = [stmt.strip() for stmt in migration_sql.split(';') if stmt.strip()]
        
        with conn.cursor() as cur:
            logger.info("Applying mastery tracking migration...")
            
            for i, statement in enumerate(statements):
                if statement:
                    try:
                        logger.info(f"Executing statement {i+1}/{len(statements)}")
                        cur.execute(statement)
                    except Exception as e:
                        if "already exists" in str(e).lower():
                            logger.info(f"Statement {i+1} skipped (already exists)")
                        else:
                            logger.error(f"Error in statement {i+1}: {e}")
                            raise
            
            conn.commit()
            logger.info("Mastery tracking migration completed successfully!")
            
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            release_db_connection(conn)
    
    return True

if __name__ == "__main__":
    success = apply_mastery_migration()
    if success:
        print("✅ Mastery tracking system successfully installed!")
        print("📊 Database now includes:")
        print("  - Topics table with prerequisites and difficulty")
        print("  - Student progress tracking")
        print("  - Quiz attempts with automatic mastery calculation")
        print("  - Learning recommendation engine")
        print("🚀 API endpoints available at /api/v1/topics, /api/v1/students/{id}/learning-path")
    else:
        print("❌ Migration failed!")
        sys.exit(1)
