import os
import uuid
import numpy as np
import soundfile as sf
from pathlib import Path
from typing import Optional
import logging
import time

logger = logging.getLogger(__name__)

# Paths
TTS_MODEL_PATH = "app/models/tts/kokoro-v0_19.onnx"
TTS_VOICES_PATH = "app/models/tts/voices.bin"

# Audio output folder
AUDIO_OUTPUT_DIR = Path("static/audio")

# Available voices
AVAILABLE_VOICES = {
    "af":       "Default Female (American)",
    "af_bella": "Bella (American Female)",
    "af_sarah": "Sarah (American Female)",
    "am_adam":  "Adam (American Male)",
    "am_michael": "Michael (American Male)",
    "bf_emma":  "Emma (British Female)",
    "bm_george": "George (British Male)",
}

DEFAULT_VOICE = "af_sarah"  # Best for interviews


class TTSService:
    """
    Kokoro TTS Service - Local Text to Speech

    Converts AI question text to audio file
    Fast, free, and works completely offline
    """

    def __init__(self):
        self.model = None
        self.is_loaded = False
        logger.info("TTSService initialized")
    
    def load_model(self):
        """Load Kokoro model into memory"""

        if self.is_loaded:
            return

        logger.info("Loading Kokoro TTS model...")

        # Check model files exist
        if not os.path.exists(TTS_MODEL_PATH):
            raise FileNotFoundError(
                f"Kokoro model not found at {TTS_MODEL_PATH}"
            )

        if not os.path.exists(TTS_VOICES_PATH):
            raise FileNotFoundError(
                f"Voices file not found at {TTS_VOICES_PATH}"
            )

        try:
            from kokoro_onnx import Kokoro

            # Direct initialization (no from_pretrained needed)
            self.model = Kokoro(TTS_MODEL_PATH, TTS_VOICES_PATH)

            self.is_loaded = True
            logger.info(" Kokoro TTS model loaded successfully!")

        except Exception as e:
            logger.error(f"Failed to load Kokoro model: {e}")
            raise


        if self.is_loaded:
            return

        logger.info("Loading Kokoro TTS model...")

        # Check model files exist
        if not os.path.exists(TTS_MODEL_PATH):
            raise FileNotFoundError(
                f"Kokoro model not found at {TTS_MODEL_PATH}. "
                "Please run the download script first."
            )

        if not os.path.exists(TTS_VOICES_PATH):
            raise FileNotFoundError(
                f"Voices file not found at {TTS_VOICES_PATH}. "
                "Please run the download script first."
            )

        try:
            from kokoro_onnx import Kokoro
            self.model = Kokoro(TTS_MODEL_PATH, TTS_VOICES_PATH)
            self.is_loaded = True
            logger.info("✅ Kokoro TTS model loaded successfully!")

        except Exception as e:
            logger.error(f"Failed to load Kokoro model: {e}")
            raise

    def ensure_output_dir(self):
        """Create output directory if not exists"""
        AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    async def text_to_speech(
        self,
        text: str,
        voice: str = DEFAULT_VOICE,
        speed: float = 1.0,
        lang: str = "en-us"
    ) -> dict:
        """
        Convert text to speech audio file

        Args:
            text: Text to convert
            voice: Voice name (default: af_sarah)
            speed: Speech speed (0.5 to 2.0, default: 1.0)
            lang: Language code (default: en-us)

        Returns:
            {
                "audio_url": "/static/audio/uuid.wav",
                "file_path": "static/audio/uuid.wav",
                "duration": 3.2,
                "text": "original text"
            }
        """

        # Load model if not loaded
        if not self.is_loaded:
            self.load_model()

        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        logger.info(f"Generating TTS for: {text[:60]}...")

        start_time = time.time()

        try:
            # Ensure output directory exists
            self.ensure_output_dir()

            # Generate unique filename
            filename = f"{uuid.uuid4()}.wav"
            file_path = AUDIO_OUTPUT_DIR / filename

            # Generate audio using Kokoro
            samples, sample_rate = self.model.create(
                text=text,
                voice=voice,
                speed=speed,
                lang=lang
            )

            # Save audio file
            sf.write(str(file_path), samples, sample_rate)

            elapsed = time.time() - start_time

            # Calculate audio duration
            audio_duration = len(samples) / sample_rate

            logger.info(f"TTS generated in {elapsed:.2f}s")
            logger.info(f"Audio duration: {audio_duration:.2f}s")
            logger.info(f"Saved to: {file_path}")

            return {
                "audio_url": f"/static/audio/{filename}",
                "file_path": str(file_path),
                "duration_seconds": round(elapsed, 2),
                "audio_duration_seconds": round(audio_duration, 2),
                "text": text,
                "voice": voice
            }

        except Exception as e:
            logger.error(f"TTS generation failed: {e}")
            raise Exception(f"TTS failed: {str(e)}")

    async def generate_question_audio(
        self,
        question_text: str,
        question_number: int
    ) -> Optional[str]:
        """
        Generate audio for interview question

        Args:
            question_text: Question to speak
            question_number: Question number (for logging)

        Returns:
            audio_url or None if failed
        """
        try:
            logger.info(f"Generating audio for Q{question_number}: {question_text[:50]}...")

            result = await self.text_to_speech(
                text=question_text,
                voice=DEFAULT_VOICE,
                speed=0.95,  # Slightly slower for clarity
                lang="en-us"
            )

            return result["audio_url"]

        except Exception as e:
            logger.warning(f"Could not generate audio for question: {e}")
            return None  # Return None instead of failing

    def get_available_voices(self) -> dict:
        """Return list of available voices"""
        return AVAILABLE_VOICES

    def cleanup_old_audio(self, max_age_hours: int = 24):
        """
        Delete old audio files to save disk space

        Args:
            max_age_hours: Delete files older than this
        """
        try:
            import time as time_module
            current_time = time_module.time()
            cutoff = current_time - (max_age_hours * 3600)

            deleted = 0
            for audio_file in AUDIO_OUTPUT_DIR.glob("*.wav"):
                if audio_file.stat().st_mtime < cutoff:
                    audio_file.unlink()
                    deleted += 1

            if deleted > 0:
                logger.info(f"Cleaned up {deleted} old audio files")

        except Exception as e:
            logger.warning(f"Audio cleanup failed: {e}")


# Singleton instance
tts_service = TTSService()