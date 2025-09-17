import logging
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.db import models
from app.api import deps
from app.core.config import settings
from app.db.session import get_db
from app.schemas.search import SearchQuery, SearchResult, SearchResultItem

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/semantic/", response_model=SearchResult)
async def semantic_search(
    *,
    query: SearchQuery,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Perform semantic search across all available content.
    
    This endpoint uses vector similarity to find the most relevant content chunks
    based on the semantic meaning of the query.
    """
    try:
        # Get the vector embedding for the query
        # This would typically call your vector database's search function
        # For example, using pgvector, Pinecone, Weaviate, etc.
        
        # For now, we'll implement a placeholder that does keyword search
        # In a real implementation, you would replace this with your vector DB search
        search_results = await crud.content.semantic_search(
            db=db,
            query=query.text,
            user_id=current_user.id,
            content_types=query.content_types,
            subject_id=query.subject_id,
            topic_ids=query.topic_ids,
            limit=query.limit,
            threshold=query.threshold,
        )
        
        # Format the results
        items = []
        for result in search_results:
            item = SearchResultItem(
                content_id=result["content_id"],
                chunk_id=result["chunk_id"],
                score=result["score"],
                text=result["text"],
                content_title=result["content_title"],
                content_type=result["content_type"],
                page_number=result.get("page_number"),
            )
            items.append(item)
        
        return SearchResult(
            query=query.text,
            total=len(items),
            results=items,
        )
        
    except Exception as e:
        logger.error(f"Error performing semantic search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your search",
        )

@router.get("/hybrid/", response_model=SearchResult)
async def hybrid_search(
    *,
    query: str = Query(..., min_length=1, description="Search query"),
    content_types: Optional[List[str]] = Query(None, description="Filter by content types"),
    subject_id: Optional[UUID] = Query(None, description="Filter by subject ID"),
    topic_ids: Optional[List[UUID]] = Query(None, description="Filter by topic IDs"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of results to return"),
    semantic_weight: float = Query(0.7, ge=0, le=1, description="Weight for semantic search (0-1)"),
    keyword_weight: float = Query(0.3, ge=0, le=1, description="Weight for keyword search (0-1)"),
    threshold: float = Query(0.5, ge=0, le=1, description="Minimum relevance score (0-1)"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Perform a hybrid search combining semantic and keyword search.
    
    This endpoint combines the strengths of both semantic search (understanding meaning)
    and keyword search (matching exact terms) to provide more relevant results.
    """
    try:
        # Normalize weights to sum to 1
        total_weight = semantic_weight + keyword_weight
        if total_weight == 0:
            semantic_weight = 0.7  # Default weights if both are 0
            keyword_weight = 0.3
        else:
            semantic_weight /= total_weight
            keyword_weight /= total_weight
        
        # Execute both searches in parallel (in a real implementation)
        # For now, we'll just call the semantic search
        search_results = await crud.content.hybrid_search(
            db=db,
            query=query,
            user_id=current_user.id,
            content_types=content_types,
            subject_id=subject_id,
            topic_ids=topic_ids,
            semantic_weight=semantic_weight,
            keyword_weight=keyword_weight,
            limit=limit,
            threshold=threshold,
        )
        
        # Format the results
        items = []
        for result in search_results:
            item = SearchResultItem(
                content_id=result["content_id"],
                chunk_id=result["chunk_id"],
                score=result["score"],
                text=result["text"],
                content_title=result["content_title"],
                content_type=result["content_type"],
                page_number=result.get("page_number"),
            )
            items.append(item)
        
        return SearchResult(
            query=query,
            total=len(items),
            results=items,
        )
        
    except Exception as e:
        logger.error(f"Error performing hybrid search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your search",
        )

@router.get("/suggest/", response_model=List[str])
async def search_suggestions(
    *,
    query: str = Query(..., min_length=1, description="Partial search query"),
    limit: int = Query(5, ge=1, le=20, description="Maximum number of suggestions to return"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get search suggestions based on partial query input.
    
    This endpoint provides autocomplete suggestions as the user types their search query.
    """
    try:
        suggestions = await crud.content.get_search_suggestions(
            db=db,
            query=query,
            user_id=current_user.id,
            limit=limit,
        )
        
        return suggestions
        
    except Exception as e:
        logger.error(f"Error getting search suggestions: {str(e)}", exc_info=True)
        # Don't fail the request if suggestions fail
        return []
