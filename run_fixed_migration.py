#!/usr/bin/env python3
"""
Run the fixed mastery tracking migration
"""

import psycopg2
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_fixed_migration():
    """Run the fixed mastery tracking migration"""
    
    # Database connection parameters
    config = {
        'host': 'localhost',
        'port': 5432,
        'dbname': 'smart_learn_uganda',
        'user': 'postgres',
        'password': 'mysecretpassword'
    }
    
    try:
        # Connect to database
        logger.info("Connecting to database...")
        conn = psycopg2.connect(**config)
        conn.autocommit = True
        
        # Read migration file
        logger.info("Reading migration file...")
        with open('migrations/002_mastery_tracking_fixed.sql', 'r') as f:
            migration_sql = f.read()
        
        # Execute migration
        logger.info("Executing migration...")
        with conn.cursor() as cur:
            cur.execute(migration_sql)
        
        logger.info("✅ Migration completed successfully!")
        
        # Verify tables were created
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('topics', 'student_topic_progress', 'content_topics', 'quiz_attempts')
                ORDER BY table_name;
            """)
            tables = cur.fetchall()
            logger.info(f"Created tables: {[t[0] for t in tables]}")
            
            # Check sample data
            cur.execute("SELECT COUNT(*) FROM topics;")
            topic_count = cur.fetchone()[0]
            logger.info(f"Sample topics inserted: {topic_count}")
            
            cur.execute("SELECT COUNT(*) FROM student_topic_progress;")
            progress_count = cur.fetchone()[0]
            logger.info(f"Sample progress records: {progress_count}")
        
        conn.close()
        logger.info("🎉 Mastery tracking system is ready!")
        
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = run_fixed_migration()
    if success:
        print("\n🚀 Next steps:")
        print("1. Test mastery tracking API endpoints at http://localhost:8000/docs")
        print("2. Integrate frontend components with mastery tracking")
        print("3. Continue with question bank and TTS features")
    else:
        print("\n💡 Please check the error messages above and fix any issues.")
