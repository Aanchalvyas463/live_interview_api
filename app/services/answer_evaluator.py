from app.models.answer import Answer, AnswerScore, AnswerFlags
from app.models.question import Question, QuestionType   
from app.providers.base import AIProvider
from typing import Tuple
import logging

logger = logging.getLogger(__name__)

class AnswerEvaluator:
    def __init__(self, provider: AIProvider):
        self.provider = provider

    async def evaluate(
        self,
        question: Question,
        answer_transcript: str
    ) -> Tuple[Answer, bool]:
        """
        Evaluate an answer
        Returns: (Answer object, needs_followup: bool)
        """

        needs_followup = False  

        try:
            # Get AI evaluation
            evaluation = await self.provider.evaluate_answer(
                question=question.text,
                answer=answer_transcript,
                expected_skills=question.expected_skills
            )

            # Build score
            score = AnswerScore(
                relevance=evaluation.get("relevance", 1),
                depth=evaluation.get("depth", 1),
                clarity=evaluation.get("clarity", 1),
                correctness=evaluation.get("correctness", 1)
            )

            # Build flags
            flags = AnswerFlags()
            for flag in evaluation.get("flags", []):
                if flag == "vague":
                    flags.is_vague = True
                elif flag == "off-topic":
                    flags.is_off_topic = True
                elif flag == "contradiction":
                    flags.contradicts_resume = True
                elif flag == "missing-skill":
                    flags.missing_skill = True
                else:
                    flags.other_flags.append(flag)

            # Determine if followup needed
            needs_followup = self._should_followup(score, flags, question)

            # Build answer object
            answer = Answer(
                question_id=question.id,
                transcript=answer_transcript,
                score=score,
                flags=flags,
                reasoning=evaluation.get("reasoning"),
                needs_followup=needs_followup,
                followup_reason=self._get_followup_reason(score, flags) if needs_followup else None
            )

        except Exception as e:
            logger.error(f"Failed to evaluate answer: {e}")
            # Create basic answer without AI evaluation on failure
            answer = Answer(
                question_id=question.id,
                transcript=answer_transcript,
                needs_followup=False
            )
            needs_followup = False

        return answer, needs_followup

    def _should_followup(
        self,
        score: AnswerScore,
        flags: AnswerFlags,
        question: Question
    ) -> bool:
        """Determine if we should ask a follow-up"""

        # Don't follow up on recruiter custom questions
        if question.source.type == QuestionType.RECRUITER_CUSTOM:
            return False

        # Don't follow up if already a follow-up
        if question.source.type == QuestionType.FOLLOWUP:
            return False

        # Follow up if answer is vague or lacks depth
        if flags.is_vague or score.depth <= 1:
            return True

        # Follow up if off-topic
        if flags.is_off_topic:
            return True

        return False

    def _get_followup_reason(
        self,
        score: AnswerScore,
        flags: AnswerFlags
    ) -> str:
        """Get reason for follow-up"""
        if flags.is_vague:
            return "Answer was too vague, need more specific details"
        if flags.is_off_topic:
            return "Answer didn't address the question"
        if score.depth <= 1:
            return "Need more technical depth"
        return "Clarification needed"

    def check_knockout_fail(
        self,
        question: Question,
        answer: Answer
    ) -> bool:
        """Check if candidate failed a knockout question"""

        if not question.source.is_knockout:
            return False

        if answer.score and answer.score.total < 6:
            return True

        return False