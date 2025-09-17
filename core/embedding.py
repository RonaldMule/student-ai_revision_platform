import torch
from sentence_transformers import SentenceTransformer
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Determine device
device = "cuda" if torch.cuda.is_available() else "cpu"
logger.info(f"Using device: {device}")

# Load the model (consider making the model name configurable later)
try:
    # Using a known good model for semantic search
    model = SentenceTransformer('all-MiniLM-L6-v2', device=device) 
    logger.info("SentenceTransformer model loaded successfully.")
except Exception as e:
    logger.error(f"Error loading SentenceTransformer model: {e}")
    model = None

# Get the embedding dimension from the model
EMBEDDING_DIM = model.get_sentence_embedding_dimension() if model else 384 # Default if model fails
logger.info(f"Embedding dimension: {EMBEDDING_DIM}")

def get_text_embedding(text: str) -> list[float] | None:
    """Generates an embedding vector for the given text."""
    if model is None:
        logger.error("Model not loaded, cannot generate embedding.")
        return None
    if not text or not isinstance(text, str):
        logger.warning("Invalid input text for embedding.")
        return None
    try:
        # Ensure text is not excessively long to avoid memory issues
        # You might want to chunk long texts before embedding
        MAX_TEXT_LENGTH = 10000 # Example limit
        embedding = model.encode(text[:MAX_TEXT_LENGTH], convert_to_tensor=False)
        return embedding.tolist() # Return as list for JSON serialization/DB storage
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        return None

def get_text_embeddings_batch(texts: list[str]) -> list[list[float]] | None:
    """Generates embeddings for a batch of texts."""
    logger.info(f"get_text_embeddings_batch called with {len(texts) if texts else 0} texts")
    
    if model is None:
        logger.error("Model not loaded, cannot generate embeddings.")
        return None
        
    if not texts or not isinstance(texts, list):
        logger.warning("Invalid input texts for batch embedding.")
        return None
    
    # Log some stats about the texts
    if texts:
        text_lengths = [len(t) if isinstance(t, str) else 0 for t in texts]
        logger.info(f"Text length stats: min={min(text_lengths)}, max={max(text_lengths)}, avg={sum(text_lengths)/len(text_lengths):.1f}")
    
    valid_texts = [str(t)[:10000] for t in texts if t and isinstance(t, str)]
    logger.info(f"After filtering, have {len(valid_texts)} valid texts")
    
    if not valid_texts:
        logger.warning("No valid texts to embed after filtering")
        return []

    try:
        logger.info(f"Generating embeddings for {len(valid_texts)} texts in batches...")
        batch_size = 16  # Reduced from 32 to 16 for better performance on CPU
        
        # Add timing information
        import time
        start_time = time.time()
        
        embeddings = model.encode(valid_texts, 
                                convert_to_tensor=False, 
                                batch_size=batch_size,
                                show_progress_bar=True)  # Added progress bar
                                
        elapsed = time.time() - start_time
        logger.info(f"Successfully generated {len(embeddings)} embeddings in {elapsed:.2f}s ({elapsed/len(valid_texts):.3f}s per text)")
        
        # Verify embedding dimensions
        if len(embeddings) > 0:
            logger.info(f"Embedding shape: {embeddings.shape}, dtype: {embeddings.dtype}")
            
        return embeddings.tolist()
    except Exception as e:
        logger.error(f"Error generating batch embeddings: {e}", exc_info=True)
        return None
