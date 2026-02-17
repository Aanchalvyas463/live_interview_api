import uuid
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class AnswerScore(BaseModel):
    relevance: int = Field(ge=0, le=3)
    depth: int = Field(ge=0, le=3)
    clarity: int = Field(ge=0, le=3)
    correctness: int = Field(ge=0, le=3)
    
    @property
    def total(self) -> int:
        return self.relevance + self.depth + self.clarity + self.correctness
    
    @property
    def percentage(self) -> float:
        return (self.total / 12) * 100

class AnswerFlags(BaseModel):
    is_vague: bool = False
    is_off_topic: bool = False
    contradicts_resume: bool = False
    missing_skill: bool = False
    other_flags: List[str] = []

class Answer(BaseModel):
    question_id: str
    transcript: str
    audio_url: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    score: Optional[AnswerScore] = None
    flags: AnswerFlags = Field(default_factory=AnswerFlags)
    reasoning: Optional[str] = None
    needs_followup: bool = False
    followup_reason: Optional[str] = None