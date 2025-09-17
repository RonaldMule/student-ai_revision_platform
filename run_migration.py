#!/usr/bin/env python3
"""
Script to run database migrations
"""

import psycopg2
import os
import sys
from pathlib import Path

def run_migration(migration_file):
    """Run a specific migration file"""
    try:
        # Database connection parameters
        conn = psycopg2.connect(
            dbname=os.getenv('POSTGRES_DB', 'smart_learn_uganda'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD', 'mysecretpassword'),
            host=os.getenv('DB_HOST', 'localhost'),
            port=os.getenv('DB_PORT', '5432')
        )
        
        # Read migration file
        migration_path = Path(migration_file)
        if not migration_path.exists():
            print(f"Migration file not found: {migration_file}")
            return False
            
        with open(migration_path, 'r', encoding='utf-8') as f:
            migration_sql = f.read()
        
        # Execute migration
        with conn.cursor() as cur:
            print(f"Running migration: {migration_file}")
            cur.execute(migration_sql)
            conn.commit()
            print("Migration completed successfully!")
            
        conn.close()
        return True
        
    except Exception as e:
        print(f"Error running migration: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python run_migration.py <migration_file>")
        sys.exit(1)
    
    migration_file = sys.argv[1]
    success = run_migration(migration_file)
    sys.exit(0 if success else 1)
