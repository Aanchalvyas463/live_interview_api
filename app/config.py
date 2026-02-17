from pydantic_settings import BaseSettings
from typing import Literal, List

class Settings(BaseSettings):
    # API Configuration
    API_VERSION: str = "v1"
    API_TITLE: str = "Live AI Interview API"
    
    # AI Providers
    DEFAULT_PROVIDER: Literal["openai", "openrouter", "gemini"] = "gemini"
    FALLBACK_PROVIDERS: List[str] = ["openrouter", "openai"]
    
    # Provider API Keys
    OPENAI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    
    # Interview Settings
    MAX_INTERVIEW_DURATION_MINUTES: int = 12
    MIN_QUESTIONS: int = 6
    MAX_QUESTIONS: int = 10
    MAX_FOLLOWUPS_PER_QUESTION: int = 2
    
    # Redis/Database
    REDIS_URL: str = "redis://localhost:6379"
    DATABASE_URL: str = "sqlite:///./interviews.db"
    
    # # Voice Settings
    # STT_PROVIDER: str = "whisper"
    # TTS_PROVIDER: str = "elevenlabs"
    
    class Config:
        env_file = ".env"

settings = Settings()