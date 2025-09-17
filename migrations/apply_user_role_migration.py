#!/usr/bin/env python
"""
Script to apply database migrations in order.
This script applies all SQL migration files in the migrations directory.
"""

import os
import sys
import logging
import psycopg2
import time
from pathlib import Path

# Configure logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Use direct connection parameters from .env file
DB_HOST = 'db'  # Use 'db' as hostname in Docker environment
DB_PORT = '5432'
DB_NAME = 'smart_learn_uganda'
DB_USER = 'postgres'
DB_PASSWORD = 'mysecretpassword'

logger.info(f"Using database connection: host={DB_HOST}, port={DB_PORT}, dbname={DB_NAME}, user={DB_USER}")

# Add a delay to ensure database is ready
logger.info("Waiting for database to be ready...")
time.sleep(5)

def ensure_migrations_table():
    """Create a table to track applied migrations if it doesn't exist."""
    conn = None
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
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
        return True
    except Exception as e:
        logger.error(f"Error creating migrations table: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

def apply_migrations():
    """Apply all migrations in order."""
    # List of migration files to apply in order
    migration_files = [
        Path(__file__).parent / "001_create_users_table.sql",
        Path(__file__).parent / "003_add_user_role.sql"
    ]
    
    conn = None
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        
        # Process each migration file
        for migration_file in migration_files:
            if not migration_file.exists():
                logger.error(f"Migration file not found: {migration_file}")
                continue
                
            migration_name = migration_file.name
            
            # Check if this migration has already been applied
            with conn.cursor() as cur:
                cur.execute("SELECT migration_name FROM migrations WHERE migration_name = %s", (migration_name,))
                if cur.fetchone() is not None:
                    logger.info(f"Migration {migration_name} already applied, skipping.")
                    continue
            
            # Read the SQL file
            with open(migration_file, 'r') as f:
                sql = f.read()
            
            # Execute the migration SQL
            try:
                with conn.cursor() as cur:
                    cur.execute(sql)
                    # Record that this migration has been applied
                    cur.execute("INSERT INTO migrations (migration_name) VALUES (%s)", (migration_name,))
                conn.commit()
                logger.info(f"Migration {migration_name} applied successfully.")
            except Exception as e:
                conn.rollback()
                logger.error(f"Error applying migration {migration_name}: {e}")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    logger.info("Starting user role migration process...")
    if ensure_migrations_table():
        if apply_migrations():
            logger.info("Migrations completed successfully.")
        else:
            logger.error("Failed to apply migrations.")
            sys.exit(1)
    else:
        logger.error("Failed to ensure migrations table exists.")
        sys.exit(1)
