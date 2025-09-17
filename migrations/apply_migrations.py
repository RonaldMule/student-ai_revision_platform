#!/usr/bin/env python
"""
Database migration script for the AI Revision Platform.
This script applies SQL migrations to set up or update the database schema.
"""

import os
import sys
import logging
import psycopg2
from pathlib import Path

# Add parent directory to path so we can import from core
sys.path.append(str(Path(__file__).parent.parent))
from utils.config import DATABASE_URL

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def apply_migration(migration_file):
    """Apply a single SQL migration file to the database."""
    logger.info(f"Applying migration: {migration_file}")
    
    # Read the SQL file
    with open(migration_file, 'r') as f:
        sql = f.read()
    
    # Connect to the database and execute the SQL
    try:
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = False
        with conn.cursor() as cur:
            # Execute the SQL commands
            cur.execute(sql)
            conn.commit()
        logger.info(f"Successfully applied migration: {migration_file}")
        return True
    except Exception as e:
        logger.error(f"Error applying migration {migration_file}: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

def apply_all_migrations():
    """Apply all SQL migration files in the migrations directory."""
    migrations_dir = Path(__file__).parent
    migration_files = sorted([
        f for f in migrations_dir.glob("*.sql")
        if f.is_file() and f.name.endswith('.sql')
    ])
    
    if not migration_files:
        logger.info("No migration files found.")
        return
    
    logger.info(f"Found {len(migration_files)} migration files.")
    
    success_count = 0
    for migration_file in migration_files:
        if apply_migration(migration_file):
            success_count += 1
    
    logger.info(f"Applied {success_count}/{len(migration_files)} migrations successfully.")

def create_migrations_table():
    """Create a table to track applied migrations if it doesn't exist."""
    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS migrations (
                    id SERIAL PRIMARY KEY,
                    migration_name VARCHAR(255) UNIQUE NOT NULL,
                    applied_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            conn.commit()
        logger.info("Migrations table created or already exists.")
    except Exception as e:
        logger.error(f"Error creating migrations table: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    logger.info("Starting database migration process...")
    create_migrations_table()
    apply_all_migrations()
    logger.info("Database migration process completed.")
