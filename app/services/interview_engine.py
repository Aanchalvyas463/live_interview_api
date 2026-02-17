from app.models.interview import InterviewSession, InterviewStatus
from app.models.question import Question, QuestionType
from app.models.answer import Answer
from app.providers.provider_factory import ProviderFactory
from app.services.question_generator import QuestionGenerator
from app.services.answer_evaluator import AnswerEvaluator
from app.config import settings
from datetime import datetime
from typing import Optional, Tuple, Literal
import logging

logger = logging.getLogger(__name__)

class InterviewEngine:
    """
    Core interview orchestration logic - The Brain of the System
    
    Responsibilities:
    - Start interview sessions
    - Process candidate answers
    - Decide next steps (follow-up, next question, complete)
    - Handle knockout scenarios
    - Manage interview state
    """
    
    def __init__(self):
        self.provider = None
        self.question_generator = None
        self.answer_evaluator = None
    
    async def initialize(self):
        """Initialize AI provider and dependent services"""
        logger.info("Initializing Interview Engine...")
        
        # Get AI provider (with automatic fallback)
        self.provider = await ProviderFactory.get_provider()
        logger.info(f"Using AI provider: {self.provider.provider_name}")
        
        # Initialize services
        self.question_generator = QuestionGenerator(self.provider)
        self.answer_evaluator = AnswerEvaluator(self.provider)
        
        logger.info("Interview Engine initialized successfully")
    
    async def start_interview(
        self,
        candidate_id: str,
        job_id: str,
        resume_data: dict,
        job_requirements: dict,
        recruiter_questions: list
    ) -> Tuple[InterviewSession, Question]:
        """
        Start a new interview session
        
        Steps:
        1. Initialize AI provider if needed
        2. Create interview session
        3. Generate complete question plan
        4. Set session to IN_PROGRESS
        5. Return session and first question
        
        Args:
            candidate_id: Unique candidate identifier
            job_id: Job posting identifier
            resume_data: Parsed resume information
            job_requirements: Job requirements and skills
            recruiter_questions: Custom questions from recruiter
        
        Returns:
            Tuple of (InterviewSession, First Question)
        """
        
        # Initialize if needed
        if not self.provider:
            await self.initialize()
        
        logger.info(f"Starting interview for candidate {candidate_id}, job {job_id}")
        
        # Create session
        session = InterviewSession(
            candidate_id=candidate_id,
            job_id=job_id,
            resume_data=resume_data,
            job_requirements=job_requirements,
            recruiter_custom_questions=recruiter_questions,
            ai_provider=self.provider.provider_name
        )
        
        logger.info(f"Created session {session.session_id}")
        
        # Generate question plan
        logger.info("Generating question plan...")
        try:
            questions = await self.question_generator.generate_question_plan(
                resume_data=resume_data,
                job_requirements=job_requirements,
                recruiter_questions=recruiter_questions
            )
            
            logger.info(f"Generated {len(questions)} questions")
            
        except Exception as e:
            logger.error(f"Failed to generate questions: {e}")
            raise Exception(f"Failed to start interview: {str(e)}")
        
        # Validate we have questions
        if not questions or len(questions) == 0:
            raise Exception("No questions generated for interview")
        
        # Set questions and status
        session.questions = questions
        session.status = InterviewStatus.IN_PROGRESS
        session.started_at = datetime.utcnow()
        
        # Get first question
        first_question = session.current_question
        
        logger.info(f"Interview started successfully. First question: {first_question.text[:50]}...")
        
        return session, first_question
    
    async def process_answer(
        self,
        session: InterviewSession,
        answer_transcript: str
    ) -> Tuple[InterviewSession, Optional[Question], Literal["next", "followup", "complete", "knockout"]]:
        """
        Process candidate's answer and determine next step
        """

        logger.info(f"Processing answer for session {session.session_id}")

        # Get current question
        current_question = session.current_question

        if not current_question:
            logger.warning("No current question - interview already complete")
            return session, None, "complete"

        logger.info(f"Current question: {current_question.text[:50]}...")
        logger.info(f"Answer received: {answer_transcript[:100]}...")

        # === Default values to avoid scope issues ===
        answer = None
        needs_followup = False

        # === STEP 1: Evaluate Answer ===
        try:
            logger.info("Evaluating answer...")
            answer, needs_followup = await self.answer_evaluator.evaluate(
                question=current_question,
                answer_transcript=answer_transcript
            )
            logger.info(f"Answer evaluated - Score: {answer.score.total if answer.score else 'N/A'}/12")
            logger.info(f"Needs follow-up: {needs_followup}")

        except Exception as e:
            logger.error(f"Failed to evaluate answer: {e}")
            # Create basic answer without AI evaluation
            from app.models.answer import Answer as AnswerModel
            answer = AnswerModel(
                question_id=current_question.id,
                transcript=answer_transcript,
                needs_followup=False
            )
            needs_followup = False

        # === STEP 2: Add Answer to Session ===
        if answer:
            session.add_answer(answer)
        logger.info(f"Total answers so far: {len(session.answers)}")

        # === STEP 3: Check Knockout Failure ===
        if answer and self.answer_evaluator.check_knockout_fail(current_question, answer):
            logger.warning("KNOCKOUT FAILURE - Ending interview early")
            session.status = InterviewStatus.COMPLETED
            session.ended_at = datetime.utcnow()
            return session, None, "knockout"

        # === STEP 4: Check Follow-up Needed ===
        if needs_followup:
            if session.total_followups_asked < settings.MAX_FOLLOWUPS_PER_QUESTION:
                logger.info("Generating follow-up question...")
                try:
                    followup_question = await self.question_generator.generate_followup_question(
                        original_question=current_question,
                        answer=answer,
                        reason=answer.followup_reason or "Need more details"
                    )

                    logger.info(f"Follow-up generated: {followup_question.text[:50]}...")

                    # Insert follow-up right after current question
                    session.questions.insert(
                        session.current_question_index + 1,
                        followup_question
                    )

                    session.total_followups_asked += 1
                    session.move_to_next_question()

                    logger.info(f"Follow-up added. Total follow-ups: {session.total_followups_asked}")

                    return session, followup_question, "followup"

                except Exception as e:
                    logger.error(f"Failed to generate follow-up: {e}")
                    logger.info("Skipping follow-up, moving to next question")
            else:
                logger.info(f"Max follow-ups reached ({settings.MAX_FOLLOWUPS_PER_QUESTION}), moving to next")

        # === STEP 5: Move to Next Question ===
        session.move_to_next_question()
        logger.info(f"Moved to question index: {session.current_question_index}")

        # === STEP 6: Check Interview Completion ===
        next_question = session.current_question

        if next_question is None:
            logger.info("Interview complete - all questions answered")
            session.status = InterviewStatus.COMPLETED
            session.ended_at = datetime.utcnow()

            duration = session.duration_minutes
            if duration:
                logger.info(f"Interview duration: {duration:.2f} minutes")

            return session, None, "complete"

        # === STEP 7: Return Next Question ===
        logger.info(f"Next question: {next_question.text[:50]}...")
        return session, next_question, "next"
    
    async def get_next_question(
        self,
        session: InterviewSession
    ) -> Optional[Question]:
        """
        Get current question from session
        """
        return session.current_question
    
    
    async def get_current_question(
        self,
        session: InterviewSession
    ) -> Optional[Question]:
        """
        Get current question (for repeat functionality)
        
        Args:
            session: Current interview session
        
        Returns:
            Current Question or None
        """
        return session.current_question
    
    async def finish_interview(
        self,
        session: InterviewSession,
        reason: str = "manual_finish"
    ) -> InterviewSession:
        """
        Force finish interview (manual or timeout)
        
        Args:
            session: Current interview session
            reason: Reason for finishing ("manual_finish", "timeout", etc.)
        
        Returns:
            Updated session with COMPLETED status
        """
        logger.info(f"Finishing interview {session.session_id}. Reason: {reason}")
        
        session.status = InterviewStatus.COMPLETED
        session.ended_at = datetime.utcnow()
        
        logger.info(f"Interview finished. Duration: {session.duration_minutes:.2f} minutes")
        logger.info(f"Questions answered: {len(session.answers)}/{len(session.questions)}")
        
        return session
    
    async def check_timeout(
        self,
        session: InterviewSession
    ) -> bool:
        """
        Check if interview has exceeded max duration
        
        Args:
            session: Current interview session
        
        Returns:
            True if timed out, False otherwise
        """
        if not session.started_at:
            return False
        
        elapsed = (datetime.utcnow() - session.started_at).total_seconds() / 60
        
        if elapsed > settings.MAX_INTERVIEW_DURATION_MINUTES:
            logger.warning(f"Interview timeout: {elapsed:.2f} minutes")
            return True
        
        return False
    
    async def handle_error(
        self,
        session: InterviewSession,
        error: Exception
    ) -> InterviewSession:
        """
        Handle interview errors gracefully
        
        Args:
            session: Current interview session
            error: Exception that occurred
        
        Returns:
            Updated session with FAILED status
        """
        logger.error(f"Interview error for session {session.session_id}: {str(error)}")
        
        session.status = InterviewStatus.FAILED
        session.ended_at = datetime.utcnow()
        
        return session
    
    async def get_interview_progress(
        self,
        session: InterviewSession
    ) -> dict:
        """
        Get current interview progress statistics
        
        Args:
            session: Current interview session
        
        Returns:
            Dictionary with progress metrics
        """
        total_questions = len(session.questions)
        answered = len(session.answers)
        remaining = total_questions - answered
        
        progress_percentage = (answered / total_questions * 100) if total_questions > 0 else 0
        
        elapsed_time = 0.0
        if session.started_at:
            elapsed_time = (datetime.utcnow() - session.started_at).total_seconds() / 60
        
        return {
            "total_questions": total_questions,
            "questions_answered": answered,
            "questions_remaining": remaining,
            "progress_percentage": round(progress_percentage, 2),
            "elapsed_minutes": round(elapsed_time, 2),
            "status": session.status.value,
            "followups_asked": session.total_followups_asked
        }


