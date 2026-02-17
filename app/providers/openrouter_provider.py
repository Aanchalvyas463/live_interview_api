from .base import AIProvider
from typing import Dict, Any, List

class OpenRouterProvider(AIProvider):
    """OpenRouter implementation - TO BE IMPLEMENTED"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        #  Initialize OpenRouter client
        raise NotImplementedError("OpenRouter provider not yet configured")
    
    async def generate_questions(self, resume_data, job_requirements, context):
        raise NotImplementedError("OpenRouter provider coming soon")
    
    async def generate_followup(self, question, answer, reason):
        raise NotImplementedError("OpenRouter provider coming soon")
    
    async def evaluate_answer(self, question, answer, expected_skills):
        raise NotImplementedError("OpenRouter provider coming soon")
    
    async def generate_final_report(self, transcript, scores):
        raise NotImplementedError("OpenRouter provider coming soon")