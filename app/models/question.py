import uuid
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class QuestionType(str, Enum):
    AI_GENERATED = "ai_generated"
    RECRUITER_CUSTOM = "recruiter_custom"
    FOLLOWUP = "followup"

class QuestionSource(BaseModel):
    type: QuestionType
    is_mandatory: bool = False
    is_knockout: bool = False
    category: Optional[str] = None

class Question(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    text: str
    source: QuestionSource
    audio_url: Optional[str] = None
    expected_skills: List[str] = []
    parent_question_id: Optional[str] = None