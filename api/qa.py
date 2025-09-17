from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import logging
import os

from core.embedding import get_text_embedding
from core.vector_store import get_vector_store
from core.database import get_chunks_by_faiss_ids
from core.llm_service import get_llm_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

class QAResponse(BaseModel):
    question: str
    answer: str
    sources: List[dict]  # List of source documents used
    model: str
    token_usage: Optional[dict]

class QuestionRequest(BaseModel):
    question: str
    max_context_chunks: int = 5
    temperature: float = 0.7

class TestRequest(BaseModel):
    question: str
    temperature: float = 0.7

@router.get("/qa", response_model=QAResponse, tags=["Q&A"])
@router.post("/qa", response_model=QAResponse, tags=["Q&A"])
async def question_answer(
    question: str = Query(None, min_length=3, description="The student's question"),
    max_context_chunks: int = Query(5, ge=1, le=10, description="Maximum number of context chunks to use"),
    temperature: float = Query(0.7, ge=0.0, le=1.0, description="Model temperature (creativity)"),
    request: QuestionRequest = None
):
    # Handle POST request with JSON body
    if request is not None:
        question = request.question
        max_context_chunks = request.max_context_chunks
        temperature = request.temperature
    
    # Ensure question is provided
    if question is None:
        raise HTTPException(status_code=400, detail="Question is required")
    """Answer a question using retrieved context and the Llama model."""
    
    try:
        # 1. Generate embedding for the question
        query_embedding = get_text_embedding(question)
        if query_embedding is None:
            raise HTTPException(status_code=500, detail="Could not process question embedding")

        # 2. Search for relevant chunks
        search_result = get_vector_store().search(query_embedding, k=max_context_chunks)
        distances, faiss_indices = search_result.distances, search_result.indices
        if not faiss_indices:
            return QAResponse(
                question=question,
                answer="I don't have enough information in my knowledge base to answer this question.",
                sources=[],
                model="llama2",
                token_usage={"total_tokens": 0}
            )

        # 3. Retrieve chunks from database
        chunks = get_chunks_by_faiss_ids(faiss_indices)
        if not chunks:
            return QAResponse(
                question=question,
                answer="I found relevant information but couldn't retrieve it. Please try again.",
                sources=[],
                model="llama2",
                token_usage={"total_tokens": 0}
            )

        # 4. Format chunks for context
        context_texts = [chunk["content"] for chunk in chunks]
        
        # 5. Generate response using LLM
        llm = get_llm_service()
        response = await llm.generate_response(
            query=question,
            context_chunks=context_texts,
            temperature=temperature
        )

        # 6. Format sources (removing duplicate documents)
        seen_docs = set()
        sources = []
        for chunk in chunks:
            doc_id = chunk["document_id"]
            if doc_id not in seen_docs:
                seen_docs.add(doc_id)
                sources.append({
                    "document_id": doc_id,
                    "filename": chunk["filename"]
                })

        return QAResponse(
            question=question,
            answer=response["response"],
            sources=sources,
            model=response["model"],
            token_usage=response.get("usage")
        )

    except Exception as e:
        logger.error(f"Error in Q&A endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/test-openai", tags=["Q&A"])
async def test_openai(request: TestRequest):
    """Test the OpenAI model directly with a POST request."""
    try:
        # Verify OpenAI API key is set
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if not openai_api_key or openai_api_key == "your-openai-api-key-here":
            return {
                "success": False,
                "error": "OpenAI API key is not properly configured. Please check your .env file.",
                "hint": "Make sure OPENAI_API_KEY is set and not the default value"
            }
            
        llm = get_llm_service()
        
        # Test with the provided question
        try:
            response = await llm.generate_response(
                query=request.question,
                context_chunks=[],  # Empty context for direct model test
                temperature=request.temperature
            )
            
            return {
                "success": True,
                "question": request.question,
                "response": response.get("response", "No response generated"),
                "model": response.get("model", "unknown"),
                "token_usage": response.get("usage")
            }
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": f"OpenAI API call failed: {str(e)}",
                "hint": "Check your OpenAI API key and internet connection"
            }
            
    except Exception as e:
        logger.error(f"Unexpected error in test_openai: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "hint": "Check server logs for more details"
        }
