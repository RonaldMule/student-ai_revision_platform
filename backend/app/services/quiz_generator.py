import json
import logging
import random
import re
from typing import Dict, List, Optional, Tuple, Any
from uuid import UUID

from pydantic import ValidationError

from app import crud, schemas
from app.db import models
from app.core.config import settings
from app.schemas.quiz import (
    QuizQuestion,
    QuestionType,
    DifficultyLevel,
    AnswerOption,
    QuizCreate,
)
from app.utils.llm import get_llm_client

logger = logging.getLogger(__name__)

class QuizGenerator:
    """Service for generating quiz questions using LLM."""
    
    def __init__(self, model_name: str = None):
        """Initialize the quiz generator with a specific LLM.
        
        Args:
            model_name: Name of the LLM to use. Defaults to settings.LLM_MODEL.
        """
        self.model_name = model_name or settings.LLM_MODEL
        self.llm = get_llm_client(model_name=self.model_name)
        
        # Default prompt templates for different question types
        self.prompt_templates = {
            QuestionType.MULTIPLE_CHOICE: (
                "Generate {num_questions} multiple choice questions based on the following text. "
                "Each question should have 4 options (A, B, C, D) with exactly one correct answer. "
                "Include an explanation for the correct answer. "
                "Format your response as a JSON array of objects with these fields: "
                "'question_text', 'options' (array of strings), 'correct_index' (0-3), and 'explanation'.\n\n"
                "Text to generate questions from:\n{content}"
            ),
            QuestionType.TRUE_FALSE: (
                "Generate {num_questions} true/false questions based on the following text. "
                "Format your response as a JSON array of objects with these fields: "
                "'question_text', 'correct_answer' (true/false), and 'explanation'.\n\n"
                "Text to generate questions from:\n{content}"
            ),
            QuestionType.SHORT_ANSWER: (
                "Generate {num_questions} short answer questions based on the following text. "
                "Format your response as a JSON array of objects with these fields: "
                "'question_text', 'expected_answer', and 'explanation'.\n\n"
                "Text to generate questions from:\n{content}"
            ),
            QuestionType.FILL_IN_THE_BLANK: (
                "Generate {num_questions} fill-in-the-blank questions based on the following text. "
                "Replace the key term with '_____' in the question text. "
                "Format your response as a JSON array of objects with these fields: "
                "'question_text' (with '_____' for the blank), 'correct_answer', and 'explanation'.\n\n"
                "Text to generate questions from:\n{content}"
            ),
        }
    
    async def generate_questions(
        self,
        content: str,
        question_type: QuestionType,
        num_questions: int = 5,
        difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> List[QuizQuestion]:
        """Generate quiz questions from the given content.
        
        Args:
            content: The text content to generate questions from.
            question_type: Type of questions to generate.
            num_questions: Number of questions to generate.
            difficulty: Difficulty level of the questions.
            tags: Optional tags for categorization.
            metadata: Additional metadata for the questions.
            
        Returns:
            List of generated quiz questions.
        """
        if not content.strip():
            raise ValueError("Content cannot be empty")
            
        if num_questions < 1:
            raise ValueError("Number of questions must be at least 1")
        
        # Get the appropriate prompt template
        prompt_template = self.prompt_templates.get(question_type)
        if not prompt_template:
            raise ValueError(f"Unsupported question type: {question_type}")
        
        # Format the prompt with the content
        prompt = prompt_template.format(
            num_questions=num_questions,
            content=content[:10000],  # Limit content length to avoid token limits
            difficulty=difficulty.value
        )
        
        try:
            # Generate questions using LLM
            response = await self.llm.generate(prompt)
            
            # Parse the response
            questions_data = self._parse_llm_response(response, question_type)
            
            # Convert to QuizQuestion objects
            questions = []
            for i, q_data in enumerate(questions_data):
                question_id = f"q_{i+1}_{question_type.value}"
                question = self._create_question(
                    question_id=question_id,
                    question_type=question_type,
                    data=q_data,
                    difficulty=difficulty,
                    tags=tags,
                    metadata=metadata
                )
                questions.append(question)
            
            return questions
            
        except Exception as e:
            logger.error(f"Error generating questions: {str(e)}", exc_info=True)
            raise
    
    def _parse_llm_response(
        self, 
        response: str, 
        question_type: QuestionType
    ) -> List[Dict[str, Any]]:
        """Parse the LLM response into a list of question data dictionaries."""
        try:
            # Try to parse as JSON first
            try:
                # Extract JSON from markdown code blocks if present
                json_match = re.search(r'```(?:json)?\n([\s\S]*?)\n```', response, re.IGNORECASE)
                if json_match:
                    response = json_match.group(1)
                
                return json.loads(response)
            except json.JSONDecodeError:
                # If not valid JSON, try to extract questions using regex
                return self._extract_questions_from_text(response, question_type)
                
        except Exception as e:
            logger.error(f"Error parsing LLM response: {str(e)}\nResponse: {response}")
            raise ValueError(f"Failed to parse LLM response: {str(e)}")
    
    def _extract_questions_from_text(
        self, 
        text: str, 
        question_type: QuestionType
    ) -> List[Dict[str, Any]]:
        """Extract questions from plain text using regex patterns."""
        questions = []
        
        if question_type == QuestionType.MULTIPLE_CHOICE:
            # Pattern for multiple choice questions
            pattern = re.compile(
                r'(?:^|\n)(\d+[.)]?\s*)(.*?)\n')
    def _create_question(
        self,
        question_id: str,
        question_type: QuestionType,
        data: Dict[str, Any],
        difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> QuizQuestion:
        """Create a QuizQuestion from raw question data."""
        if question_type == QuestionType.MULTIPLE_CHOICE:
            options = []
            for i, option_text in enumerate(data.get('options', [])):
                options.append(AnswerOption(
                    id=str(i),
                    text=option_text,
                    is_correct=i == data.get('correct_index', -1),
                    explanation=data.get('explanation') if i == data.get('correct_index', -1) else None
                ))
            
            return QuizQuestion(
                id=question_id,
                question_type=question_type,
                question_text=data.get('question_text', '').strip(),
                options=options,
                correct_answer=data.get('correct_index', 0),
                explanation=data.get('explanation'),
                difficulty=difficulty,
                tags=tags or [],
                metadata=metadata or {}
            )
            
        elif question_type == QuestionType.TRUE_FALSE:
            return QuizQuestion(
                id=question_id,
                question_type=question_type,
                question_text=data.get('question_text', '').strip(),
                correct_answer=bool(data.get('correct_answer', False)),
                explanation=data.get('explanation'),
                difficulty=difficulty,
                tags=tags or [],
                metadata=metadata or {}
            )
            
        elif question_type == QuestionType.SHORT_ANSWER:
            return QuizQuestion(
                id=question_id,
                question_type=question_type,
                question_text=data.get('question_text', '').strip(),
                correct_answer=data.get('expected_answer', '').strip(),
                explanation=data.get('explanation'),
                difficulty=difficulty,
                tags=tags or [],
                metadata=metadata or {}
            )
            
        elif question_type == QuestionType.FILL_IN_THE_BLANK:
            return QuizQuestion(
                id=question_id,
                question_type=question_type,
                question_text=data.get('question_text', '').strip(),
                correct_answer=data.get('correct_answer', '').strip(),
                explanation=data.get('explanation'),
                difficulty=difficulty,
                tags=tags or [],
                metadata=metadata or {}
            )
            
        else:
            raise ValueError(f"Unsupported question type: {question_type}")

# Create a singleton instance
quiz_generator = QuizGenerator()
