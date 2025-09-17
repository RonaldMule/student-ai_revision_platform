from typing import List, Optional, Dict, Any
import logging
import requests
import json
import os
import traceback
from functools import lru_cache
import time
from dataclasses import dataclass
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LLaMARequest(BaseModel):
    prompt: str
    temperature: float = 0.7
    max_tokens: int = 1024
    top_p: float = 0.9

class LLaMAError(Exception):
    """Custom exception for LLaMA service errors."""
    pass

DEFAULT_SYSTEM_PROMPT = """You are a helpful AI tutor for Ugandan students. 
Your task is to help students understand academic concepts and answer their questions.
Base your responses ONLY on the provided context. If the context doesn't contain 
enough information to answer the question, say so. For mathematical or scientific 
questions, explain step by step."""

@dataclass
class LLaMAResponse:
    """Structured response from LLaMA model."""
    response: str
    usage: Dict[str, int]
    timing: Dict[str, float]

class LLaMAMetrics:
    """Track performance metrics for LLaMA requests."""
    def __init__(self):
        self.start_time = time.time()
        self.load_time = 0
        self.first_token_time = 0
        self.total_time = 0
        self.received_first_token = False

    def mark_load_complete(self):
        """Mark when model load is complete."""
        self.load_time = time.time() - self.start_time

    def mark_first_token(self):
        """Mark when first token is received."""
        if not self.received_first_token:
            self.first_token_time = time.time() - self.start_time
            self.received_first_token = True

    def mark_complete(self):
        """Mark when response is complete."""
        self.total_time = time.time() - self.start_time

    def get_metrics(self) -> Dict[str, float]:
        """Get timing metrics."""
        return {
            "load_time_ms": round(self.load_time * 1000, 2),
            "first_token_ms": round(self.first_token_time * 1000, 2),
            "total_time_ms": round(self.total_time * 1000, 2)
        }

class LLaMAService:
    def __init__(
        self,
        model: str = "llama2",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        base_url: Optional[str] = None,
        request_timeout: int = 60
    ):
        """Initialize the LLaMA service."""
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.base_url = base_url or os.getenv("LLAMA_API_URL", "http://localhost:11434")
        self.api_url = f"{self.base_url}/api/generate"
        self.request_timeout = request_timeout

        logger.info(f"Initialized LLaMAService with model={model}, base_url={self.base_url}")

        try:
            self._validate_connection()
        except Exception as e:
            logger.error(f"Failed to validate LLaMA connection: {e}")
            raise LLaMAError(f"Failed to initialize LLaMA service: {e}")

    def _validate_connection(self):
        """Validate connection to LLaMA service."""
        try:
            response = requests.get(f"{self.base_url}/api/version", timeout=5)
            response.raise_for_status()
            logger.info("Successfully validated connection to LLaMA service")
        except requests.exceptions.RequestException as e:
            raise LLaMAError(f"Failed to connect to LLaMA service at {self.base_url}: {e}")

    def _format_context(self, context_chunks: List[str]) -> str:
        """Format context chunks into a single string."""
        return "\n\n".join(chunk.strip() for chunk in context_chunks if chunk.strip())

    def _create_prompt(self, query: str, context_chunks: List[str], system_prompt: Optional[str] = None) -> str:
        """Create a formatted prompt with context for the model."""
        system_prompt = system_prompt or DEFAULT_SYSTEM_PROMPT
        context = self._format_context(context_chunks)
        prompt = f"""System: {system_prompt}

Context:
{context}

Question: {query}"""
        logger.debug(f"Generated prompt:\n{prompt}")
        return prompt

    def generate_response(
        self,
        query: str,
        context_chunks: Optional[List[str]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLaMAResponse:
        """
        Generate a response from the LLaMA model based on the query and context.

        Args:
            query (str): The user query or question.
            context_chunks (List[str], optional): Context to guide the model's answer.
            temperature (float, optional): Sampling temperature.
            max_tokens (int, optional): Maximum number of tokens for the output.
            system_prompt (str, optional): Custom system prompt.

        Returns:
            LLaMAResponse: Model response with usage statistics and timing metrics.
        """
        if not query.strip():
            raise LLaMAError("Query cannot be empty")

        metrics = LLaMAMetrics()
        
        try:
            context_chunks = context_chunks or []
            temperature = temperature or self.temperature
            max_tokens = max_tokens or self.max_tokens

            prompt = self._create_prompt(query, context_chunks, system_prompt)
            data = {
                "model": self.model,
                "prompt": prompt,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
                **kwargs
            }

            logger.info(f"Sending request to {self.api_url}")
            
            try:
                response = requests.post(
                    self.api_url,
                    json=data,
                    headers={"Content-Type": "application/json"},
                    timeout=self.request_timeout,
                    stream=True
                )
                response.raise_for_status()
                metrics.mark_load_complete()
            except requests.exceptions.Timeout:
                raise LLaMAError(f"Request timed out after {self.request_timeout} seconds")
            except requests.exceptions.RequestException as e:
                raise LLaMAError(f"Failed to send request: {e}")

            full_response = ""
            total_tokens = 0
            prompt_tokens = 0
            completion_tokens = 0
            last_error = None

            for line in response.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line.decode())
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to decode JSON chunk: {e}")
                    continue

                if chunk.get("error"):
                    last_error = chunk["error"]
                    logger.error(f"Error in response chunk: {last_error}")
                    continue

                if "response" in chunk:
                    metrics.mark_first_token()
                    full_response += chunk["response"]
                    completion_tokens += 1

                prompt_tokens = chunk.get("prompt_eval_count", prompt_tokens)
                total_tokens = chunk.get("eval_count", total_tokens)

                if chunk.get("done", False):
                    break

            metrics.mark_complete()

            if last_error:
                raise LLaMAError(f"Error in model response: {last_error}")

            if not full_response.strip():
                raise LLaMAError("Received empty response from model")

            return LLaMAResponse(
                response=full_response.strip(),
                usage={
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens
                },
                timing=metrics.get_metrics()
            )

        except LLaMAError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}\n{traceback.format_exc()}")
            raise LLaMAError(f"Unexpected error while generating response: {e}")

@lru_cache()
def get_llm_service() -> LLaMAService:
    """Get or create the LLaMA service singleton."""
    return LLaMAService()
