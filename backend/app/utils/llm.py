import json
import logging
from typing import Any, Dict, List, Optional, Union

import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)

class LLMClient:
    """Client for interacting with language models."""
    
    def __init__(self, model_name: str = None, api_key: str = None, **kwargs):
        """Initialize the LLM client.
        
        Args:
            model_name: Name of the model to use.
            api_key: API key for the LLM provider.
            **kwargs: Additional arguments to pass to the client.
        """
        self.model_name = model_name or settings.LLM_MODEL
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.client = AsyncOpenAI(api_key=self.api_key, **kwargs)
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """Generate text from a prompt.
        
        Args:
            prompt: The prompt to generate text from.
            max_tokens: Maximum number of tokens to generate.
            temperature: Controls randomness (0.0 = deterministic, 1.0 = creative).
            **kwargs: Additional arguments to pass to the completion API.
            
        Returns:
            The generated text.
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that generates high-quality quiz questions."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            # Extract the generated text from the response
            if response.choices and len(response.choices) > 0:
                return response.choices[0].message.content
            else:
                raise ValueError("No choices returned from the model")
                
        except Exception as e:
            logger.error(f"Error generating text: {str(e)}", exc_info=True)
            raise
    
    async def generate_structured(
        self,
        prompt: str,
        response_model: BaseModel,
        max_retries: int = 3,
        **kwargs
    ) -> BaseModel:
        """Generate structured data from a prompt.
        
        Args:
            prompt: The prompt to generate text from.
            response_model: Pydantic model for the expected response structure.
            max_retries: Maximum number of retries on parsing errors.
            **kwargs: Additional arguments to pass to the completion API.
            
        Returns:
            An instance of response_model with the generated data.
        """
        # Convert the response model to a JSON schema
        schema = response_model.schema()
        schema_str = json.dumps(schema, indent=2)
        
        # Create a system message that describes the expected output format
        system_message = (
            f"You are a helpful assistant that generates structured data. "
            f"Your response must be a valid JSON object that matches this schema:\n\n"
            f"{schema_str}\n\n"
            "Only include the JSON object in your response, without any additional text or markdown formatting."
        )
        
        for attempt in range(max_retries):
            try:
                # Generate the response
                response = await self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": prompt}
                    ],
                    **kwargs
                )
                
                # Extract the generated text
                if response.choices and len(response.choices) > 0:
                    content = response.choices[0].message.content
                    
                    # Clean up the response (remove markdown code blocks if present)
                    content = content.strip()
                    if content.startswith("```json"):
                        content = content[7:]
                    if content.endswith("```"):
                        content = content[:-3]
                    content = content.strip()
                    
                    # Parse the JSON response
                    data = json.loads(content)
                    
                    # Validate against the response model
                    return response_model(**data)
                
            except (json.JSONDecodeError, ValidationError) as e:
                if attempt == max_retries - 1:
                    logger.error(f"Failed to parse response after {max_retries} attempts: {str(e)}")
                    raise ValueError(f"Failed to generate valid {response_model.__name__} after {max_retries} attempts") from e
                logger.warning(f"Failed to parse response (attempt {attempt + 1}/{max_retries}): {str(e)}")
                continue
                
            except Exception as e:
                logger.error(f"Error generating structured data: {str(e)}", exc_info=True)
                raise
        
        raise ValueError(f"Failed to generate valid {response_model.__name__} after {max_retries} attempts")

# Create a singleton instance
def get_llm_client(model_name: str = None, **kwargs) -> LLMClient:
    """Get a configured LLM client.
    
    Args:
        model_name: Name of the model to use. Defaults to settings.LLM_MODEL.
        **kwargs: Additional arguments to pass to the LLM client.
        
    Returns:
        An instance of LLMClient.
    """
    return LLMClient(model_name=model_name, **kwargs)
