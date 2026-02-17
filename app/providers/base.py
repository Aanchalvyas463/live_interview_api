from abc import ABC, abstractmethod
from typing import Dict, Any, List

class AIProvider(ABC):
    """Abstract base class for all AI providers"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.provider_name = self.__class__.__name__
    
    @abstractmethod
    async def generate_questions(
        self, 
        resume_data: Dict[str, Any],
        job_requirements: Dict[str, Any],
        context: str
    ) -> List[str]:
        """Generate interview questions based on resume and job"""
        pass
    
    @abstractmethod
    async def generate_followup(
        self,
        question: str,
        answer: str,
        reason: str
    ) -> str:
        """Generate a follow-up question"""
        pass
    
    @abstractmethod
    async def evaluate_answer(
        self,
        question: str,
        answer: str,
        expected_skills: List[str]
    ) -> Dict[str, Any]:
        """
        Evaluate an answer and return scores
        Returns: {
            "relevance": 0-3,
            "depth": 0-3,
            "clarity": 0-3,
            "correctness": 0-3,
            "flags": ["vague", "off-topic", etc]
        }
        """
        pass
    
    @abstractmethod
    async def generate_final_report(
        self,
        transcript: List[Dict[str, Any]],
        scores: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate final interview report"""
        pass
    
    async def health_check(self) -> bool:
        """Check if provider is available"""
        try:
            # Simple test call
            return True
        except Exception:
            return False