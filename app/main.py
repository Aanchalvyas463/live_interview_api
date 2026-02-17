from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.v1.interview import router as interview_router
from app.config import settings
import logging
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description="Live AI Avatar Interviewer API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create static folder
os.makedirs("static/audio", exist_ok=True)

# Serve static audio files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(interview_router)

@app.get("/")
async def root():
    return {
        "service": "Live AI Interview API",
        "version": settings.API_VERSION,
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Live AI Interview API",
        "version": settings.API_VERSION
    }

@app.on_event("startup")
async def startup_event():
    logger.info("=" * 50)
    logger.info("Live AI Interview API Starting...")
    logger.info(f"Version: {settings.API_VERSION}")
    logger.info(f"Default Provider: {settings.DEFAULT_PROVIDER}")
    logger.info("=" * 50)

    # Load Whisper STT model
    logger.info("Loading Whisper STT model...")
    try:
        from app.services.voice_service import voice_service
        voice_service.load_model()
        logger.info("Whisper STT model ready!")
    except Exception as e:
        logger.warning(f"Whisper failed to load: {e}")

    # Load Kokoro TTS model
    logger.info("Loading Kokoro TTS model...")
    try:
        from app.services.tts_service import tts_service
        tts_service.load_model()
        logger.info("Kokoro TTS model ready!")
    except Exception as e:
        logger.warning(f"Kokoro TTS failed to load: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Live AI Interview API Shutting Down...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
