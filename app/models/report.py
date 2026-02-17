from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Literal
from datetime import datetime

class TranscriptEntry(BaseModel):
    question: str
    answer: str
    timestamp: datetime
    score: Optional[Dict[str, int]] = None

class InterviewReport(BaseModel):
    session_id: str
    candidate_id: str
    job_id: str
    
    # Scores
    overall_fit_score: int = Field(ge=0, le=100)
    skills_match_score: int = Field(ge=0, le=100)
    communication_score: int = Field(ge=0, le=100)
    
    # Analysis
    strengths: List[str] = []
    weaknesses: List[str] = []
    red_flags: List[str] = []
    evidence: List[str] = []
    
    # Recommendation
    recommendation: Literal["SHORTLIST", "HOLD", "REJECT"]
    summary: str
    
    # Full transcript
    transcript: List[TranscriptEntry] = []
    
    # Metadata
    interview_duration_minutes: float
    total_questions_asked: int
    generated_at: datetime = Field(default_factory=datetime.utcnow)