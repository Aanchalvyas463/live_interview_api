from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid
from app.models.question import Question
from app.models.answer import Answer

class InterviewStatus(str, Enum):
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"

class InterviewSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    candidate_id: str
    job_id: str
    
    # Context
    resume_data: Dict[str, Any]
    job_requirements: Dict[str, Any]
    recruiter_custom_questions: List[str] = []
    
    # State
    status: InterviewStatus = InterviewStatus.CREATED
    current_question_index: int = 0
    questions: List[Question] = []
    answers: List[Answer] = []
    
    # Timestamps
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    
    # Provider info
    ai_provider: str = "gemini"
    
    # Metadata
    total_followups_asked: int = 0
    
    @property
    def duration_minutes(self) -> Optional[float]:
        if self.started_at and self.ended_at:
            delta = self.ended_at - self.started_at
            return delta.total_seconds() / 60
        return None
    
    @property
    def current_question(self) -> Optional[Question]:
        if 0 <= self.current_question_index < len(self.questions):
            return self.questions[self.current_question_index]
        return None
    
    def add_answer(self, answer: Answer):
        self.answers.append(answer)
    
    def move_to_next_question(self):
        self.current_question_index += 1