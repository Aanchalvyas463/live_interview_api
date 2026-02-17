"""
Mock AI Provider for testing without API keys
"""
from .base import AIProvider
from app.models.question import Question, QuestionSource, QuestionType
from app.models.answer import Answer, AnswerScore, AnswerFlags
import logging
import uuid
import random

logger = logging.getLogger(__name__)

class MockProvider(AIProvider):
    """Mock AI provider for testing without API keys"""
    
    def __init__(self, api_key: str = "mock-key"):
        """Initialize mock provider"""
        super().__init__(api_key)
        self.provider_name = "mock"
        logger.info("Mock AI provider initialized")
    
    def __str__(self):
        """String representation for debugging"""
        return f"MockProvider({self.provider_name})"
    
    async def health_check(self) -> bool:
        """Mock health check - always returns True"""
        return True
    
    async def generate_questions(
        self, 
        resume_data: dict, 
        job_requirements: dict, 
        num_questions: int = 5,
        context: str = ""
    ) -> list:
        """Generate mock questions"""
        
        mock_questions = [
            "Tell me about a time when you had to solve a complex problem.",
            "Describe a situation where you had to work with a difficult team member.",
            "What's your approach to learning new technologies?",
            "How do you handle tight deadlines and pressure?",
            "Describe your experience with agile development methodologies."
        ]
        
        questions = []
        for i in range(min(num_questions, len(mock_questions))):
            question_text = str(mock_questions[i])  # Ensure it's a string
            questions.append(Question(
                id=str(uuid.uuid4()),
                text=question_text,
                type="ai_generated",
                source={"type": "ai_generated", "is_mandatory": False, "is_knockout": False, "source_type": "experience"},
                category="experience"
            ))
        
        return questions
    
    async def evaluate_answer(
        self, 
        question: Question, 
        answer: str, 
        job_requirements: dict
    ) -> Answer:
        """Generate mock answer evaluation"""
        
        # Mock scoring
        scores = {
            "relevance": random.randint(6, 9),
            "depth": random.randint(5, 8),
            "clarity": random.randint(6, 9),
            "correctness": random.randint(5, 8)
        }
        
        return Answer(
            id=str(uuid.uuid4()),
            text=answer,
            score=AnswerScore(**scores),
            flags=AnswerFlags(
                needs_followup=random.choice([True, False]),
                is_knockout=False,
                requires_clarification=False
            ),
            evaluation=f"Mock evaluation: Good answer with scores {scores}"
        )
    
    async def generate_followup_question(
        self, 
        original_question: Question, 
        answer: Answer, 
        reason: str
    ) -> Question:
        """Generate mock follow-up question"""
        
        followups = [
            "Could you provide more specific details about that?",
            "What was the outcome of that situation?",
            "How did you measure the success of your approach?",
            "What would you do differently next time?"
        ]
        
        return Question(
            id=str(uuid.uuid4()),
            text=random.choice(followups),
            type="followup",
            source={"type": "ai_generated", "is_mandatory": False, "is_knockout": False, "source_type": "followup"},
            category="followup"
        )
    
    async def generate_followup(
        self,
        question: str,
        answer: str,
        reason: str
    ) -> str:
        """Generate mock follow-up question (alias for generate_followup_question)"""
        
        followup_question = await self.generate_followup_question(
            Question(id="1", text=question, type=QuestionType.BEHAVIORAL, source=QuestionSource.AI_GENERATED, category="test", difficulty="medium"),
            Answer(id="1", text=answer, score=AnswerScore(relevance=7, depth=6, clarity=8, correctness=7), flags=AnswerFlags()),
            reason
        )
        
        return followup_question.text
    
    async def generate_report(
        self, 
        session_data: dict
    ) -> dict:
        """Generate mock interview report"""
        
        return {
            "overall_score": random.randint(70, 90),
            "summary": "Mock interview summary: Candidate performed well with good communication skills.",
            "strengths": ["Technical knowledge", "Problem-solving", "Communication"],
            "areas_for_improvement": ["Could provide more specific examples", "Consider mentioning metrics"],
            "recommendation": "Proceed to next interview round" if random.randint(70, 90) > 80 else "Consider additional technical assessment"
        }
    
    async def generate_final_report(
        self,
        session_data: dict
    ) -> dict:
        """Generate mock final interview report (alias for generate_report)"""
        return await self.generate_report(session_data)
