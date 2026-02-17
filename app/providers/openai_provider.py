from .base import AIProvider
from typing import Dict, Any, List

class OpenAIProvider(AIProvider):
    """OpenAI GPT-4 implementation - TO BE IMPLEMENTED"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        # Initialize OpenAI client when API key is available
        # import openai
        # self.client = openai.OpenAI(api_key=api_key)
        raise NotImplementedError("OpenAI provider not yet configured")
    
    async def generate_questions(self, resume_data, job_requirements, context):
        raise NotImplementedError("OpenAI provider coming soon")
    
    async def generate_followup(self, question, answer, reason):
        raise NotImplementedError("OpenAI provider coming soon")
    
    async def evaluate_answer(self, question, answer, expected_skills):
        raise NotImplementedError("OpenAI provider coming soon")
    
    async def generate_final_report(self, transcript, scores):
        raise NotImplementedError("OpenAI provider coming soon")