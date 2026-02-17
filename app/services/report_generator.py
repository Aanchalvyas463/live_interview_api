from app.models.interview import InterviewSession
from app.models.report import InterviewReport, TranscriptEntry
from app.providers.base import AIProvider
from app.providers.provider_factory import ProviderFactory
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class ReportGenerator:
    """
    Generate comprehensive interview reports
    
    Responsibilities:
    - Build transcript from session
    - Aggregate scores
    - Generate AI-powered final analysis
    - Create recruiter-friendly report
    """
    
    def __init__(self):
        self.provider = None
    
    async def initialize(self):
        """Initialize AI provider for report generation"""
        if not self.provider:
            logger.info("Initializing Report Generator...")
            self.provider = await ProviderFactory.get_provider()
            logger.info(f"Using provider: {self.provider.provider_name}")
    
    async def generate_report(
        self,
        session: InterviewSession
    ) -> InterviewReport:
        """
        Generate final interview report
        
        Steps:
        1. Initialize provider
        2. Build transcript
        3. Collect scores
        4. Generate AI analysis
        5. Create final report
        
        Args:
            session: Completed interview session
        
        Returns:
            InterviewReport with all analysis
        """
        
        logger.info(f"Generating report for session {session.session_id}")
        
        # Initialize if needed
        await self.initialize()
        
        # Build transcript
        logger.info("Building transcript...")
        transcript = self._build_transcript(session)
        logger.info(f"Transcript built with {len(transcript)} entries")
        
        # Collect scores
        logger.info("Collecting scores...")
        scores = self._collect_scores(session)
        
        # Calculate basic metrics
        avg_score = self._calculate_average_score(session)
        logger.info(f"Average answer score: {avg_score:.2f}/12")
        
        # Generate AI report
        logger.info("Generating AI analysis...")
        try:
            ai_report = await self.provider.generate_final_report(
                transcript=[t.dict() for t in transcript],
                scores=scores
            )
            logger.info("AI analysis completed")
            
        except Exception as e:
            logger.error(f"Failed to generate AI report: {e}")
            # Fallback to basic report
            ai_report = self._generate_fallback_report(session, avg_score)
        
        # Build final report
        report = InterviewReport(
            session_id=session.session_id,
            candidate_id=session.candidate_id,
            job_id=session.job_id,
            overall_fit_score=ai_report["overall_fit_score"],
            skills_match_score=ai_report["skills_match_score"],
            communication_score=ai_report["communication_score"],
            strengths=ai_report["strengths"],
            weaknesses=ai_report["weaknesses"],
            red_flags=ai_report["red_flags"],
            evidence=ai_report.get("evidence", []),
            recommendation=ai_report["recommendation"],
            summary=ai_report["summary"],
            transcript=transcript,
            interview_duration_minutes=session.duration_minutes or 0,
            total_questions_asked=len(session.answers)
        )
        
        logger.info(f"Report generated - Recommendation: {report.recommendation}")
        
        return report
    
    def _build_transcript(self, session: InterviewSession) -> List[TranscriptEntry]:
        """
        Build Q&A transcript from session
        
        Args:
            session: Interview session
        
        Returns:
            List of TranscriptEntry objects
        """
        transcript = []
        
        for answer in session.answers:
            # Find corresponding question
            question = next(
                (q for q in session.questions if q.id == answer.question_id),
                None
            )
            
            if question:
                transcript.append(TranscriptEntry(
                    question=question.text,
                    answer=answer.transcript,
                    timestamp=answer.timestamp,
                    score=answer.score.dict() if answer.score else None
                ))
            else:
                logger.warning(f"Question not found for answer: {answer.question_id}")
        
        return transcript
    
    def _collect_scores(self, session: InterviewSession) -> List[Dict[str, Any]]:
        """
        Collect all scores from session
        
        Args:
            session: Interview session
        
        Returns:
            List of score dictionaries
        """
        scores = []
        
        for i, answer in enumerate(session.answers):
            question = next(
                (q for q in session.questions if q.id == answer.question_id),
                None
            )
            
            score_dict = {
                "question_number": i + 1,
                "question": question.text if question else "Unknown",
                "answer": answer.transcript,
                "score": answer.score.dict() if answer.score else None,
                "flags": answer.flags.dict() if answer.flags else None,
                "reasoning": answer.reasoning
            }
            
            scores.append(score_dict)
        
        return scores
    
    def _calculate_average_score(self, session: InterviewSession) -> float:
        """
        Calculate average score across all answers
        
        Args:
            session: Interview session
        
        Returns:
            Average score (0-12)
        """
        scored_answers = [
            a for a in session.answers 
            if a.score is not None
        ]
        
        if not scored_answers:
            return 0.0
        
        total = sum(a.score.total for a in scored_answers)
        return total / len(scored_answers)
    
    def _generate_fallback_report(
        self,
        session: InterviewSession,
        avg_score: float
    ) -> Dict[str, Any]:
        """
        Generate basic report when AI fails
        
        Args:
            session: Interview session
            avg_score: Average answer score
        
        Returns:
            Basic report dictionary
        """
        
        logger.info("Generating fallback report (AI unavailable)")
        
        # Convert average score to percentage
        score_percentage = int((avg_score / 12) * 100)
        
        # Determine recommendation based on score
        if score_percentage >= 75:
            recommendation = "SHORTLIST"
        elif score_percentage >= 50:
            recommendation = "HOLD"
        else:
            recommendation = "REJECT"
        
        # Collect red flags
        red_flags = []
        for answer in session.answers:
            if answer.flags:
                if answer.flags.is_vague:
                    red_flags.append("Vague answers detected")
                if answer.flags.is_off_topic:
                    red_flags.append("Off-topic responses")
                if answer.flags.contradicts_resume:
                    red_flags.append("Contradictions with resume")
        
        # Remove duplicates
        red_flags = list(set(red_flags))
        
        return {
            "overall_fit_score": score_percentage,
            "skills_match_score": score_percentage,
            "communication_score": score_percentage,
            "strengths": ["Completed interview"],
            "weaknesses": ["Requires detailed review"],
            "red_flags": red_flags,
            "evidence": [],
            "recommendation": recommendation,
            "summary": f"Candidate completed {len(session.answers)} questions with an average score of {score_percentage}%. Manual review recommended."
        }