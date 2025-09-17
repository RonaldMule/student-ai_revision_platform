import psycopg2
import psycopg2.pool
import psycopg2.extras
import logging
import time
import os
from typing import List, Dict
from utils.config import DATABASE_URL

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection pool
connection_pool = None

def wait_for_db(max_retries=5, delay=5):
    """Wait for the database to become available."""
    for attempt in range(max_retries):
        try:
            conn = psycopg2.connect(
                dbname=os.getenv('POSTGRES_DB', 'smart_learn_uganda'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD', 'mysecretpassword'),
                host=os.getenv('DB_HOST', 'db'),
                port=os.getenv('DB_PORT', '5432')
            )
            conn.close()
            logger.info("Database is available")
            return True
        except psycopg2.OperationalError as e:
            if attempt < max_retries - 1:
                logger.warning(f"Database not ready, retrying in {delay} seconds... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(delay)
            else:
                logger.error(f"Failed to connect to database after {max_retries} attempts")
                raise
    return False

def init_connection_pool():
    """Initializes the PostgreSQL connection pool."""
    global connection_pool
    if connection_pool is None:
        try:
            # Wait for database to be ready
            wait_for_db()
            
            connection_pool = psycopg2.pool.SimpleConnectionPool(
                minconn=1,
                maxconn=10,
                dbname=os.getenv('POSTGRES_DB', 'smart_learn_uganda'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD', 'mysecretpassword'),
                host=os.getenv('DB_HOST', 'db'),
                port=os.getenv('DB_PORT', '5432')
            )
            logger.info("Connection pool initialized successfully.")
        except psycopg2.OperationalError as e:
            logger.error(f"Database connection error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize connection pool: {e}")
            raise

def get_db_connection():
    """Gets a connection from the pool."""
    if connection_pool is None:
        init_connection_pool()
    try:
        return connection_pool.getconn()
    except Exception as e:
        logger.error(f"Failed to get connection from pool: {e}")
        raise

def release_db_connection(conn):
    """Releases a connection back to the pool."""
    if connection_pool and conn:
        connection_pool.putconn(conn)

def close_connection_pool():
    """Closes all connections in the pool."""
    global connection_pool
    if connection_pool:
        logger.info("Closing connection pool.")
        connection_pool.closeall()
        connection_pool = None
        logger.info("Connection pool closed.")

def initialize_database():
    """Creates the necessary tables if they don't exist for the MVP."""
    commands = (
        """
        CREATE TABLE IF NOT EXISTS documents (
            id SERIAL PRIMARY KEY,
            filename VARCHAR(255) NOT NULL,
            upload_time TIMESTAMPTZ DEFAULT NOW(),
            status VARCHAR(50) DEFAULT 'processing', -- e.g., processing, indexed, failed
            metadata JSONB NULL -- Optional: Store things like original class/subject if provided
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS text_chunks (
            id SERIAL PRIMARY KEY,
            document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
            chunk_index INTEGER NOT NULL, -- Order of the chunk within the document
            content TEXT NOT NULL,
            faiss_id BIGINT UNIQUE, -- Link to the vector in FAISS (can be NULL initially)
            created_at TIMESTAMPTZ DEFAULT NOW(),
            UNIQUE (document_id, chunk_index) -- Ensure chunks are unique per document
        );
        """,
        """CREATE INDEX IF NOT EXISTS idx_text_chunks_document_id ON text_chunks(document_id);""",
        """CREATE INDEX IF NOT EXISTS idx_text_chunks_faiss_id ON text_chunks(faiss_id);"""
    )
    
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            for command in commands:
                logger.debug(f"Executing DB command: {command[:100]}...")
                cur.execute(command)
            conn.commit()
        logger.info("Database tables checked/created successfully.")
    except Exception as e:
        logger.error(f"Error initializing database tables: {e}")
        if conn:
            conn.rollback()
        # Depending on severity, you might want to raise the exception
    finally:
        if conn:
            release_db_connection(conn)

# Initialize pool and DB on module load (or use FastAPI startup event)
# init_connection_pool() 
# initialize_database()

# --- CRUD Operations (Examples - to be expanded in specific modules/services) ---

def add_document_record(filename: str, metadata: dict = None) -> int | None:
    """Adds a new document record and returns its ID."""
    sql = "INSERT INTO documents (filename, metadata, status) VALUES (%s, %s, 'processing') RETURNING id;"
    conn = None
    doc_id = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (filename, psycopg2.extras.Json(metadata) if metadata else None))
            doc_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Created document record for {filename} with ID: {doc_id}")
            return doc_id
    except Exception as e:
        logger.error(f"Error adding document record for {filename}: {e}")
        if conn: conn.rollback()
        return None
    finally:
        if conn: release_db_connection(conn)

def get_document_by_hash(file_hash: str):
    """Retrieve a document row by file hash."""
    sql = "SELECT * FROM documents WHERE file_hash = %s;"
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (file_hash,))
            doc = cur.fetchone()
            return doc
    except Exception as e:
        logger.error(f"Error fetching document by hash: {e}")
        return None
    finally:
        if conn: release_db_connection(conn)

def insert_document_with_hash(filename: str, file_hash: str, metadata: dict = None, status: str = 'processing', **kwargs) -> int | None:
    """Insert a document with filename and file_hash. kwargs can include other columns as needed."""
    cols = ["filename", "file_hash", "metadata", "status"] + list(kwargs.keys())
    vals = [filename, file_hash, psycopg2.extras.Json(metadata) if metadata else None, status] + list(kwargs.values())
    placeholders = ', '.join(['%s'] * len(vals))
    colnames = ', '.join(cols)
    sql = f"INSERT INTO documents ({colnames}) VALUES ({placeholders}) RETURNING id;"
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, vals)
            doc_id = cur.fetchone()[0]
            conn.commit()
            logger.info(f"Inserted document '{filename}' with hash {file_hash} (ID: {doc_id})")
            return doc_id
    except Exception as e:
        logger.error(f"Error inserting document with hash: {e}")
        if conn: conn.rollback()
        return None
    finally:
        if conn: release_db_connection(conn)

def update_document_status(doc_id: int, status: str):
    """Updates the status of a document."""
    sql = "UPDATE documents SET status = %s WHERE id = %s;"
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, (status, doc_id))
            conn.commit()
            logger.info(f"Updated status for document ID {doc_id} to {status}")
    except Exception as e:
        logger.error(f"Error updating status for document {doc_id}: {e}")
        if conn: conn.rollback()
    finally:
        if conn: release_db_connection(conn)

def add_text_chunks_batch(chunk_data_list: List[Dict], batch_size: int = 1000) -> Dict:
    """Batch insert text chunks with transaction management and error handling.
    
    Args:
        chunk_data_list: List of chunk data dictionaries
        batch_size: Number of chunks per sub-batch
        
    Returns:
        dict: Statistics about the insertion {'inserted': int, 'failed': int, 'total': int}
    """
    import time
    start_time = time.time()
    
    logger.info(f"Starting add_text_chunks_batch with {len(chunk_data_list)} chunks")
    
    # Log the first chunk to debug structure
    if chunk_data_list and len(chunk_data_list) > 0:
        logger.info(f"First chunk data: {chunk_data_list[0]}")
        # Verify all required keys are present
        required_keys = ['document_id', 'chunk_index', 'content', 'faiss_id']
        missing_keys = [key for key in required_keys if key not in chunk_data_list[0]]
        if missing_keys:
            logger.error(f"Missing required keys in chunk data: {missing_keys}")
            logger.error(f"Available keys: {list(chunk_data_list[0].keys())}")
            return {'inserted': 0, 'failed': len(chunk_data_list), 'total': len(chunk_data_list)}
    
    if not chunk_data_list:
        logger.warning("No chunks provided for insertion")
        return {'inserted': 0, 'failed': 0, 'total': 0}

    stats = {'inserted': 0, 'failed': 0, 'total': len(chunk_data_list)}
    conn = None
    
    try:
        # Get connection with timeout
        import time
        conn_start = time.time()
        logger.info("Getting database connection for batch insert")
        conn = get_db_connection()
        logger.info(f"Got database connection in {time.time() - conn_start:.2f}s")
        
        if conn is None:
            logger.error("Failed to get database connection for batch insert")
            return {'inserted': 0, 'failed': stats['total'], 'total': stats['total']}

        # Start transaction and optimize for bulk insert
        logger.info("Setting autocommit to False and configuring session parameters")
        conn.autocommit = False
        with conn.cursor() as cur:
            # Set session parameters for bulk loading
            cur.execute("""
                SET LOCAL synchronous_commit = OFF;
                SET LOCAL maintenance_work_mem = '1GB';
                SET LOCAL temp_buffers = '1GB';
                SET LOCAL work_mem = '256MB';
            """)
            logger.info("Session parameters set successfully")
            
            # Process in sub-batches for better memory management
            logger.info(f"Processing {len(chunk_data_list)} chunks in batches of {batch_size}")
            for i in range(0, len(chunk_data_list), batch_size):
                batch_start = time.time()
                sub_batch = chunk_data_list[i:i + batch_size]
                logger.info(f"Processing sub-batch {i//batch_size + 1}/{(len(chunk_data_list) + batch_size - 1)//batch_size} with {len(sub_batch)} chunks")
                try:
                    values_to_insert = [
                        (chunk_data['document_id'],
                         chunk_data['chunk_index'],
                         chunk_data['content'],
                         chunk_data['faiss_id'])
                        for chunk_data in sub_batch
                    ]
                    logger.info(f"Prepared {len(values_to_insert)} values for insertion")
                except KeyError as ke:
                    logger.error(f"KeyError when preparing values: {ke}. Expected keys: document_id, chunk_index, content, faiss_id")
                    logger.error(f"Actual keys in first chunk: {list(sub_batch[0].keys()) if sub_batch else 'No chunks'}")
                    stats['failed'] += len(sub_batch)
                    continue

                try:
                    # Use execute_values for better performance
                    logger.info(f"Executing SQL insert for {len(values_to_insert)} values")
                    psycopg2.extras.execute_values(
                        cur,
                        """
                        INSERT INTO text_chunks 
                            (document_id, chunk_index, content, faiss_id)
                        VALUES %s 
                        ON CONFLICT (faiss_id) DO UPDATE 
                        SET document_id = EXCLUDED.document_id,
                            chunk_index = EXCLUDED.chunk_index,
                            content = EXCLUDED.content,
                            updated_at = NOW()
                        """,
                        values_to_insert,
                        template=None,
                        page_size=250  # Smaller page size for better memory management
                    )
                    
                    inserted = cur.rowcount
                    stats['inserted'] += inserted
                    stats['failed'] += len(sub_batch) - inserted
                    
                    # Log progress for larger batches
                    if len(chunk_data_list) > batch_size:
                        progress = (i + len(sub_batch)) / len(chunk_data_list) * 100
                        batch_time = time.time() - batch_start
                        logger.info(f"Batch insert progress: {progress:.1f}% ({stats['inserted']} inserted) in {batch_time:.2f}s")

                except psycopg2.Error as e:
                    # Log the error but continue with next batch
                    logger.error(f"Error inserting sub-batch: {e}", exc_info=True)
                    logger.error(f"First value in failed batch: {values_to_insert[0] if values_to_insert else 'No values'}")
                    stats['failed'] += len(sub_batch)
                    logger.warning(f"Rolling back sub-batch {i//batch_size + 1}")
                    conn.rollback()  # Rollback this sub-batch only
                    continue

            # Commit the entire transaction
            logger.info("Attempting to commit all successful sub-batches to database")
            commit_start = time.time()
            try:
                conn.commit()
                logger.info(f"Commit successful in {time.time() - commit_start:.2f}s")
            except psycopg2.Error as e:
                logger.error(f"Error during final commit: {e}", exc_info=True)
                conn.rollback()
                stats['inserted'] = 0
                stats['failed'] = stats['total']
                
            logger.info(
                f"Batch insert complete. "
                f"Inserted: {stats['inserted']}, "
                f"Failed: {stats['failed']}, "
                f"Total: {stats['total']}, "
                f"Total time: {time.time() - start_time:.2f}s"
            )

    except Exception as e:
        logger.error(f"Unexpected error during batch insert: {e}", exc_info=True)
        if conn:
            conn.rollback()
        stats['failed'] = stats['total']
        stats['inserted'] = 0
    finally:
        if conn:
            # Reset session parameters
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        RESET synchronous_commit;
                        RESET maintenance_work_mem;
                        RESET temp_buffers;
                        RESET work_mem;
                    """)
                conn.commit()
            except:
                pass
            conn.autocommit = True
            release_db_connection(conn)

    return stats

def get_chunks_by_faiss_ids(faiss_ids: list[int]) -> list[dict]:
    """Retrieves text chunks based on their FAISS IDs."""
    if not faiss_ids:
        return []
        
    sql = """
        SELECT tc.id, tc.document_id, tc.chunk_index, tc.content, d.filename 
        FROM text_chunks tc
        JOIN documents d ON tc.document_id = d.id
        WHERE tc.faiss_id = ANY(%s::bigint[])
        ORDER BY tc.document_id, tc.chunk_index; -- Maintain some order
    """
    conn = None
    results = []
    try:
        conn = get_db_connection()
        # Use DictCursor to get results as dictionaries
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(sql, (faiss_ids,))
            results = [dict(row) for row in cur.fetchall()]
            logger.info(f"Retrieved {len(results)} chunks for {len(faiss_ids)} FAISS IDs.")
            return results
    except Exception as e:
        logger.error(f"Error retrieving chunks by FAISS IDs: {e}")
        return []
    finally:
        if conn: release_db_connection(conn)
