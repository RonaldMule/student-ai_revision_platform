from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
import logging
from typing import List, Optional

from core.embedding import get_text_embedding
from core.vector_store import get_vector_store # Singleton getter
from core.database import get_chunks_by_faiss_ids

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

class SearchResultItem(BaseModel):
    document_id: int
    filename: str
    chunk_id: int
    chunk_index: int
    content: str
    # We can add similarity_score later if needed, requires getting it from FAISS and passing it through
    # similarity_score: Optional[float] = None 

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]

@router.get("/search", response_model=SearchResponse, tags=["Search"])
async def search_content(
    query: str = Query(..., min_length=3, description="The search query string."),
    top_k: int = Query(5, ge=1, le=50, description="Number of top results to return.")
):
    """Searches the indexed content for a given query."""
    if not query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    logger.info(f"Received search query: '{query}', top_k: {top_k}")

    # 1. Generate embedding for the query
    query_embedding = get_text_embedding(query)
    if query_embedding is None:
        logger.error(f"Could not generate embedding for query: {query}")
        raise HTTPException(status_code=500, detail="Could not process query embedding.")

    # 2. Search FAISS index
    # vector_store.search returns distances (inner product) and indices (FAISS internal IDs)
    search_result = get_vector_store().search(query_embedding, k=top_k)
    distances, faiss_indices = search_result.distances, search_result.indices
    
    if not faiss_indices:
        logger.info(f"No results found in FAISS for query: {query}")
        return SearchResponse(query=query, results=[])

    logger.info(f"FAISS search returned {len(faiss_indices)} indices for query: {query}")
    # logger.debug(f"FAISS indices: {faiss_indices}, Distances: {distances}")

    # 3. Retrieve chunk details from PostgreSQL using FAISS IDs
    # Note: faiss_indices are BIGINT in the DB schema for text_chunks.faiss_id
    # Ensure they are passed correctly (list of integers is fine for psycopg2 ANY(%s))
    retrieved_chunks = get_chunks_by_faiss_ids(faiss_ids=faiss_indices)
    
    if not retrieved_chunks:
        logger.info(f"No chunks found in DB for FAISS indices: {faiss_indices} (Query: {query})")
        # This might indicate a desync between FAISS and DB, or faiss_ids not yet in DB if indexing is slow
        return SearchResponse(query=query, results=[])

    logger.info(f"Retrieved {len(retrieved_chunks)} chunks from DB for query: {query}")

    # 4. Format results
    # We need to map the retrieved_chunks (which are ordered by DB) back to the FAISS search order if desired
    # Or, if order from DB is fine (e.g. if it was ordered by similarity implicitly or explicitly)
    # For now, we'll create a mapping from faiss_id to its original distance (similarity)
    # faiss_id_to_distance = {idx: dist for idx, dist in zip(faiss_indices, distances)}

    search_results = []
    for chunk_data in retrieved_chunks:
        # The order of retrieved_chunks might not match the order from faiss_indices 
        # if get_chunks_by_faiss_ids doesn't preserve it or if some faiss_ids are missing. 
        # For robust scoring, you'd iterate through faiss_indices and then find the matching chunk.
        search_results.append(SearchResultItem(
            document_id=chunk_data['document_id'],
            filename=chunk_data['filename'],
            chunk_id=chunk_data['id'],
            chunk_index=chunk_data['chunk_index'],
            content=chunk_data['content'],
            # similarity_score=faiss_id_to_distance.get(chunk_data['faiss_id'])
        ))
    
    # Optional: Re-sort results based on the original FAISS distances if needed
    # This is important if the order from get_chunks_by_faiss_ids is not guaranteed
    # to match the similarity order from FAISS.
    # For now, assuming the DB result order is acceptable or roughly corresponds.

    return SearchResponse(query=query, results=search_results)
