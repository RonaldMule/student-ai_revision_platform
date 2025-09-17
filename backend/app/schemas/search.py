from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, validator

class SearchQuery(BaseModel):
    """Schema for search query parameters."""
    text: str = Field(..., min_length=1, max_length=1000, description="Search query text")
    content_types: Optional[List[str]] = Field(
        None, 
        description="Filter by content types (e.g., ['pdf', 'text'])"
    )
    subject_id: Optional[UUID] = Field(
        None, 
        description="Filter by subject ID"
    )
    topic_ids: Optional[List[UUID]] = Field(
        None,
        description="Filter by topic IDs"
    )
    limit: int = Field(
        10,
        ge=1,
        le=100,
        description="Maximum number of results to return"
    )
    threshold: float = Field(
        0.5,
        ge=0,
        le=1,
        description="Minimum relevance score (0-1)"
    )
    include_metadata: bool = Field(
        False,
        description="Whether to include additional metadata in results"
    )

    @validator('text')
    def validate_text(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Search text cannot be empty")
        return v

class SearchResultItem(BaseModel):
    """Schema for a single search result item."""
    content_id: UUID = Field(..., description="ID of the content")
    chunk_id: UUID = Field(..., description="ID of the specific chunk")
    score: float = Field(..., ge=0, le=1, description="Relevance score (0-1)")
    text: str = Field(..., description="The matching text snippet")
    content_title: str = Field(..., description="Title of the content")
    content_type: str = Field(..., description="Type of the content (e.g., 'pdf', 'text')")
    page_number: Optional[int] = Field(None, description="Page number, if applicable")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata about the result"
    )
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v),
        }

class SearchResult(BaseModel):
    """Schema for search results."""
    query: str = Field(..., description="The original search query")
    total: int = Field(..., ge=0, description="Total number of results found")
    results: List[SearchResultItem] = Field(..., description="List of search results")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata about the search"
    )

class SearchSuggestion(BaseModel):
    """Schema for search suggestions."""
    text: str = Field(..., description="Suggested search query")
    score: float = Field(..., ge=0, le=1, description="Relevance score (0-1)")
    type: str = Field(..., description="Type of suggestion (e.g., 'query', 'content')")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata about the suggestion"
    )

class SearchFacetItem(BaseModel):
    """Schema for a single facet item."""
    value: str = Field(..., description="Facet value")
    count: int = Field(..., ge=0, description="Number of results for this facet")
    selected: bool = Field(False, description="Whether this facet is currently selected")

class SearchFacet(BaseModel):
    """Schema for search facets."""
    name: str = Field(..., description="Facet name (e.g., 'content_type', 'subject')")
    label: str = Field(..., description="Display label for the facet")
    type: str = Field(..., description="Type of facet (e.g., 'terms', 'range')")
    items: List[SearchFacetItem] = Field(..., description="List of facet items")

class SearchResponse(BaseModel):
    """Comprehensive search response schema."""
    query: str = Field(..., description="The original search query")
    total: int = Field(..., ge=0, description="Total number of results found")
    results: List[SearchResultItem] = Field(..., description="List of search results")
    facets: List[SearchFacet] = Field(
        default_factory=list,
        description="Search facets for filtering"
    )
    suggestions: List[SearchSuggestion] = Field(
        default_factory=list,
        description="Search suggestions"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the search"
    )

class SearchType(str, Enum):
    """Types of search that can be performed."""
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    VECTOR = "vector"

class SearchRequest(BaseModel):
    """Unified search request schema."""
    query: str = Field(..., min_length=1, description="Search query text")
    search_type: SearchType = Field(
        SearchType.HYBRID,
        description="Type of search to perform"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None,
        description="Filters to apply to the search"
    )
    limit: int = Field(
        10,
        ge=1,
        le=100,
        description="Maximum number of results to return"
    )
    offset: int = Field(
        0,
        ge=0,
        description="Pagination offset"
    )
    include_facets: bool = Field(
        False,
        description="Whether to include facets in the response"
    )
    include_suggestions: bool = Field(
        False,
        description="Whether to include search suggestions in the response"
    )
    
    class Config:
        json_encoders = {
            SearchType: lambda v: v.value,
        }
