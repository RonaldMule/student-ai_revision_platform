import faiss
import numpy as np
import os
import logging
import threading
import time
import psycopg2
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from .embedding import EMBEDDING_DIM
from utils.config import FAISS_INDEX_PATH, DATABASE_URL

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

FAISS_INDEX_PATH = "data/faiss_index/vector.index"
TEMP_INDEX_PATH = "data/faiss_index/vector.index.tmp"

# Default FAISS index parameters
NLIST = 100  # Number of clusters for IVF index
NPROBE = 10  # Number of clusters to search

# Ensure directories exist
os.makedirs(os.path.dirname(FAISS_INDEX_PATH), exist_ok=True)

@dataclass
class SearchResult:
    """Structured search result from FAISS."""
    distances: List[float]
    indices: List[int]
    
def get_next_faiss_id_from_db():
    """Get the next available FAISS ID from the database"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        with conn.cursor() as cur:
            # Get the maximum FAISS ID from the database
            cur.execute("SELECT COALESCE(MAX(faiss_id) + 1, 0) FROM text_chunks")
            next_id = cur.fetchone()[0]
            logger.info(f"Next available FAISS ID from database: {next_id}")
            return next_id
    except Exception as e:
        logger.error(f"Error getting next FAISS ID from database: {e}")
        # If we can't get the ID from the database, return None
        # This will cause the vector store to use its internal counter
        return None
    finally:
        if 'conn' in locals() and conn:
            conn.close()

class VectorStore:
    def __init__(
        self, 
        index_path: str = FAISS_INDEX_PATH,
        dimension: int = EMBEDDING_DIM,
        nlist: int = NLIST,  # Number of clusters for IVF index
        nprobe: int = NPROBE   # Number of clusters to search
    ):
        self.index_path = index_path
        self.dimension = dimension
        self.nlist = nlist
        self.nprobe = nprobe
        self._lock = threading.Lock()  # For thread-safe operations
        self.index = self._load_index()
        
    def _create_new_index(self) -> faiss.Index:
        """Creates a new optimized FAISS index."""
        # For small datasets (< 1M vectors), use IndexFlatIP
        # For larger datasets, use IVF index for better search performance
        quantizer = faiss.IndexFlatIP(self.dimension)
        index = faiss.IndexIVFFlat(quantizer, self.dimension, self.nlist, faiss.METRIC_INNER_PRODUCT)
        
        # Initialize the index
        if not index.is_trained:
            # Create random vectors for training if no data available
            training_vectors = np.random.normal(0, 1, (max(self.nlist * 100, 10000), self.dimension)).astype('float32')
            faiss.normalize_L2(training_vectors)
            index.train(training_vectors)
        
        index.nprobe = self.nprobe  # Set number of clusters to search
        return index

    def _load_index(self) -> faiss.Index:
        """Loads the FAISS index with error recovery."""
        if os.path.exists(self.index_path):
            try:
                logger.info(f"Loading FAISS index from {self.index_path}")
                index = faiss.read_index(self.index_path)
                
                # Validate index
                if index.d != self.dimension:
                    logger.warning(f"Index dimension mismatch! Expected {self.dimension}, found {index.d}")
                    return self._handle_corrupted_index()
                
                # Set search parameters
                if isinstance(index, faiss.IndexIVFFlat):
                    index.nprobe = self.nprobe
                
                logger.info(f"FAISS index loaded successfully with {index.ntotal} vectors")
                return index
                
            except Exception as e:
                logger.error(f"Error loading FAISS index: {e}")
                return self._handle_corrupted_index()
        else:
            logger.info("No existing index found, creating new one")
            return self._create_new_index()

    def _handle_corrupted_index(self) -> faiss.Index:
        """Handles corrupted index by creating backup and new index."""
        try:
            if os.path.exists(self.index_path):
                backup_path = f"{self.index_path}.backup.{int(time.time())}"
                os.rename(self.index_path, backup_path)
                logger.info(f"Backed up corrupted index to {backup_path}")
        except Exception as e:
            logger.error(f"Failed to backup corrupted index: {e}")
        
        return self._create_new_index()

    def save_index(self, temporary: bool = True) -> bool:
        """
        Saves the index with atomic operation support.
        
        Args:
            temporary: If True, saves to temporary file first
        """
        with self._lock:
            try:
                save_path = TEMP_INDEX_PATH if temporary else self.index_path
                logger.info(f"Saving FAISS index with {self.index.ntotal} vectors to {save_path}")
                
                faiss.write_index(self.index, save_path)
                
                if temporary:
                    os.replace(TEMP_INDEX_PATH, self.index_path)
                
                logger.info("FAISS index saved successfully")
                return True
                
            except Exception as e:
                logger.error(f"Error saving FAISS index: {e}")
                if os.path.exists(TEMP_INDEX_PATH):
                    try:
                        os.remove(TEMP_INDEX_PATH)
                    except:
                        pass
                return False

    def add_embeddings(
        self, 
        embeddings: List[List[float]], 
        batch_size: int = 10000
    ) -> Optional[List[int]]:
        """
        Adds embeddings to the index in batches with optimized memory usage.
        
        Args:
            embeddings: List of embedding vectors
            batch_size: Number of vectors to process in each batch
            
        Returns:
            List of assigned FAISS IDs or None if failed
        """
        if not embeddings:
            return []
            
        with self._lock:
            try:
                all_ids = []
                total_vectors = len(embeddings)
                
                # Process in batches to manage memory
                for i in range(0, total_vectors, batch_size):
                    batch = embeddings[i:i + batch_size]
                    vectors = np.array(batch).astype('float32')
                    
                    # Validate dimensions
                    if vectors.shape[1] != self.dimension:
                        raise ValueError(
                            f"Embedding dimension mismatch. Expected {self.dimension}, "
                            f"got {vectors.shape[1]}"
                        )
                    
                    # Normalize vectors for inner product similarity
                    faiss.normalize_L2(vectors)
                
                # Get the next available FAISS ID from the database
                if i == 0:  # Only check on the first batch
                    next_id_from_db = get_next_faiss_id_from_db()
                    if next_id_from_db is not None and next_id_from_db > self.index.ntotal:
                        # We need to add dummy vectors to align with database IDs
                        dummy_count = next_id_from_db - self.index.ntotal
                        logger.info(f"Adding {dummy_count} dummy vectors to align FAISS index with database")
                        if dummy_count > 0:
                            dummy_vectors = np.zeros((dummy_count, self.dimension), dtype='float32')
                            faiss.normalize_L2(dummy_vectors)
                            self.index.add(dummy_vectors)
                            logger.info(f"FAISS index now has {self.index.ntotal} vectors")
                
                # Add to index and track IDs
                start_id = self.index.ntotal
                logger.info(f"Adding vectors to FAISS: start_id={start_id}, vectors.shape={vectors.shape}")
                self.index.add(vectors)
                end_id = self.index.ntotal
                logger.info(f"After adding: end_id={end_id}, added {end_id - start_id} vectors")
                batch_ids = list(range(start_id, end_id))
                logger.info(f"Generated batch_ids: {batch_ids[:5]}{'...' if len(batch_ids) > 5 else ''}")
                all_ids.extend(batch_ids)
                
                # Log progress for large batches
                if total_vectors > batch_size:
                    progress = (i + len(batch)) / total_vectors * 100
                    logger.info(f"Adding embeddings: {progress:.1f}% complete")
                
                # Save after successful addition
                if self.save_index():
                    logger.info(f"Successfully added {len(all_ids)} embeddings. Index size: {self.index.ntotal}")
                    logger.info(f"Returning FAISS IDs: {all_ids[:5]}{'...' if len(all_ids) > 5 else ''}")
                    return all_ids
                else:
                    logger.error("Failed to save index after adding embeddings")
                    return None
                    
            except Exception as e:
                logger.error(f"Error adding embeddings to FAISS index: {e}", exc_info=True)
                return None

    def search(
        self, 
        query_embedding: List[float], 
        k: int = 5,
        min_similarity: float = 0.5
    ) -> SearchResult:
        """
        Searches for similar vectors with quality filtering.
        
        Args:
            query_embedding: Query vector
            k: Number of results to return
            min_similarity: Minimum cosine similarity threshold
            
        Returns:
            SearchResult with distances and indices
        """
        if self.index.ntotal == 0:
            return SearchResult(distances=[], indices=[])
            
        try:
            # Prepare query vector
            query = np.array([query_embedding]).astype('float32')
            faiss.normalize_L2(query)
            
            # Perform search
            distances, indices = self.index.search(query, k)
            
            # Filter by similarity threshold
            distances = distances[0].tolist()
            indices = indices[0].tolist()
            
            filtered_results = [
                (d, i) for d, i in zip(distances, indices)
                if d >= min_similarity and i != -1
            ]
            
            if filtered_results:
                filtered_distances, filtered_indices = zip(*filtered_results)
                return SearchResult(
                    distances=list(filtered_distances),
                    indices=list(filtered_indices)
                )
            return SearchResult(distances=[], indices=[])
            
        except Exception as e:
            logger.error(f"Error searching FAISS index: {e}")
            return SearchResult(distances=[], indices=[])

# Initialize vector store (thread-safe singleton)
_vector_store_lock = threading.Lock()
_vector_store = None

def get_vector_store() -> VectorStore:
    """Thread-safe singleton getter for VectorStore."""
    global _vector_store
    if _vector_store is None:
        with _vector_store_lock:
            if _vector_store is None:
                _vector_store = VectorStore()
    return _vector_store
