from app.providers.base import AIProvider
from app.models.question import Question, QuestionSource, QuestionType
from typing import List, Dict, Any
from app.models.interview import Answer
import logging
logger = logging.getLogger(__name__)


class QuestionGenerator:
    def __init__(self, provider: AIProvider):
        self.provider = provider
    
    async def generate_question_plan(
        self,
        resume_data: Dict[str, Any],
        job_requirements: Dict[str, Any],
        recruiter_questions: List[str]
    ) -> List[Question]:
        """
        Generate complete question plan for interview
        
        Order:
        1. Knockout custom questions first
        2. AI-generated personalized questions
        3. Remaining recruiter custom questions
        """
        
        questions = []
        
        # 1. Add knockout questions first
        knockout_questions = [
            q for q in recruiter_questions 
            if self._is_knockout_question(q)
        ]
        
        for q_text in knockout_questions:
            questions.append(Question(
                text=q_text,
                source=QuestionSource(
                    type=QuestionType.RECRUITER_CUSTOM,
                    is_mandatory=True,
                    is_knockout=True
                )
            ))
        
        # 2. Generate AI questions
        ai_questions = await self.provider.generate_questions(
            resume_data,
            job_requirements,
            context="Initial screening interview"
        )
        
        for q_text in ai_questions:
            questions.append(Question(
                text=q_text,
                source=QuestionSource(
                    type=QuestionType.AI_GENERATED,
                    is_mandatory=False
                ),
                expected_skills=self._extract_skills(q_text, job_requirements)
            ))
        
        # 3. Add remaining custom questions
        remaining_custom = [
            q for q in recruiter_questions 
            if not self._is_knockout_question(q)
        ]
        
        for q_text in remaining_custom:
            questions.append(Question(
                text=q_text,
                source=QuestionSource(
                    type=QuestionType.RECRUITER_CUSTOM,
                    is_mandatory=True
                )
            ))
        
        return questions
    
    async def generate_followup_question(
        self,
        original_question: Question,
        answer: Answer,
        reason: str
    ) -> Question:
        """Generate a follow-up question"""
        
        followup_text = await self.provider.generate_followup(
            question=original_question.text,
            answer=answer.transcript,
            reason=reason
        )
        
        return Question(
            text=followup_text,
            source=QuestionSource(
                type=QuestionType.FOLLOWUP,
                is_mandatory=False
            ),
            parent_question_id=original_question.id,
            expected_skills=original_question.expected_skills
        )
    
    def _is_knockout_question(self, question: str) -> bool:
        """Detect if question is a knockout question"""
        knockout_keywords = [
            "notice period",
            "expected ctc",
            "salary expectation",
            "willing to relocate",
            "work permit"
        ]
        return any(kw in question.lower() for kw in knockout_keywords)
    
    def _extract_skills(self, question: str, job_requirements: Dict) -> List[str]:
        """Extract relevant skills from question"""
        # Simple implementation - can be improved
        skills = job_requirements.get("required_skills", [])
        mentioned_skills = [
            skill for skill in skills 
            if skill.lower() in question.lower()
        ]
        return mentioned_skills