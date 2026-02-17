from google import genai
from typing import Dict, Any, List
from .base import AIProvider
import json


class GeminiProvider(AIProvider):
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.client = genai.Client(api_key=api_key)
        self.model_name = "models/gemini-2.5-flash"

    def _clean_json(self, text: str) -> str:
        """Remove markdown wrappers if model returns ```json blocks"""
        return text.strip().replace("```json", "").replace("```", "")

    async def generate_questions(
        self,
        resume_data: Dict[str, Any],
        job_requirements: Dict[str, Any],
        context: str
    ) -> List[str]:
        """Generate personalized questions"""

        prompt = f"""
        You are an expert interviewer. Generate 5 technical interview questions.

        CANDIDATE RESUME:
        {json.dumps(resume_data, indent=2)}

        JOB REQUIREMENTS:
        {json.dumps(job_requirements, indent=2)}

        CONTEXT: {context}

        Generate questions that:
        1. Validate real experience (not just keywords)
        2. Detect depth of knowledge
        3. Are specific to their resume claims

        Return ONLY a JSON array of questions:
        ["question 1", "question 2", "question 3", "question 4", "question 5"]
        """

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt
        )

        cleaned = self._clean_json(response.text)
        return json.loads(cleaned)

    async def generate_followup(
        self,
        question: str,
        answer: str,
        reason: str
    ) -> str:
        """Generate follow-up question"""

        prompt = f"""
        Original Question: {question}
        Candidate Answer: {answer}
        Reason for follow-up: {reason}

        Generate ONE specific follow-up question to dig deeper.
        Return only the question text, nothing else.
        """

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt
        )

        return response.text.strip()

    async def evaluate_answer(
        self,
        question: str,
        answer: str,
        expected_skills: List[str]
    ) -> Dict[str, Any]:
        """Evaluate answer quality"""

        prompt = f"""
Question: {question}
Answer: {answer}
Expected Skills: {', '.join(expected_skills)}

Evaluate this answer and return JSON:

{{
    "relevance": 0-3,
    "depth": 0-3,
    "clarity": 0-3,
    "correctness": 0-3,
    "flags": ["vague", "off-topic", "contradiction", etc],
    "reasoning": "brief explanation"
}}

Return ONLY valid JSON.
"""

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt
        )

        cleaned = self._clean_json(response.text)
        return json.loads(cleaned)

    async def generate_final_report(
        self,
        transcript: List[Dict[str, Any]],
        scores: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate comprehensive report"""

        prompt = f"""
Interview Transcript:
{json.dumps(transcript, indent=2)}

Answer Scores:
{json.dumps(scores, indent=2)}

Generate a final hiring report in JSON format:

{{
    "overall_fit_score": 0-100,
    "skills_match_score": 0-100,
    "communication_score": 0-100,
    "strengths": ["strength 1", "strength 2"],
    "weaknesses": ["weakness 1"],
    "red_flags": ["flag 1"],
    "evidence": ["evidence 1"],
    "recommendation": "SHORTLIST" | "HOLD" | "REJECT",
    "summary": "2-3 sentence summary"
}}

Return ONLY valid JSON.
"""

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt
        )

        cleaned = self._clean_json(response.text)
        return json.loads(cleaned)
