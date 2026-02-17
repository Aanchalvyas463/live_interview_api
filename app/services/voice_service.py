import whisper
import torch
from pathlib import Path
from typing import Optional
import logging
import time

logger = logging.getLogger(__name__)


class VoiceService:
    """
    Local Whisper Speech-to-Text Service

    Handles:
    - Loading Whisper model (once at startup)
    - Transcribing audio files
    - Supporting multiple languages
    """

    # Available models (size vs accuracy vs speed):
    # tiny   → fastest, least accurate (~75MB)
    # base   → fast, decent accuracy (~150MB)
    # small  → balanced (~500MB)  ← RECOMMENDED
    # medium → slower, more accurate (~1.5GB)
    # large  → slowest, most accurate (~3GB)

    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"VoiceService initialized. Device: {self.device}")

    def load_model(self):
        """
        Load Whisper model into memory
        Called once at startup
        """
        if self.model is not None:
            return  # Already loaded

        logger.info(f"Loading Whisper model: {self.model_size}...")
        logger.info("(First time will download the model - please wait)")

        start_time = time.time()

        try:
            self.model = whisper.load_model(
                self.model_size,
                device=self.device
            )

            elapsed = time.time() - start_time
            logger.info(f" Whisper model loaded in {elapsed:.2f}s on {self.device}")

        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise Exception(f"Could not load Whisper model: {str(e)}")

    async def transcribe(
        self,
        audio_file_path: str,
        language: Optional[str] = None,
        task: str = "transcribe"
    ) -> dict:
        """
        Transcribe audio file to text

        Args:
            audio_file_path: Path to audio file
            language: Language code (e.g., "en", "hi")
                     None = auto-detect
            task: "transcribe" or "translate" (to English)

        Returns:
            {
                "transcript": "transcribed text",
                "language": "detected language",
                "duration": 12.5,
                "confidence": 0.95
            }
        """

        # Load model if not loaded
        if self.model is None:
            self.load_model()

        # Validate file exists
        if not Path(audio_file_path).exists():
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")

        logger.info(f"Transcribing: {audio_file_path}")
        logger.info(f"Language: {language or 'auto-detect'}")

        start_time = time.time()

        try:
            # Whisper transcription options
            options = {
                "task": task,
                "fp16": False,  # Use fp32 for CPU compatibility
            }

            # Add language if specified
            if language:
                options["language"] = language

            # Run transcription
            result = self.model.transcribe(
                audio_file_path,
                **options
            )

            elapsed = time.time() - start_time

            # Extract results
            transcript = result["text"].strip()
            detected_language = result.get("language", "unknown")

            logger.info(f" Transcription complete in {elapsed:.2f}s")
            logger.info(f"Language detected: {detected_language}")
            logger.info(f"Transcript: {transcript[:100]}...")

            return {
                "transcript": transcript,
                "language": detected_language,
                "duration": elapsed,
                "segments": result.get("segments", []),
            }

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise Exception(f"Transcription failed: {str(e)}")

    async def transcribe_with_timestamps(
        self,
        audio_file_path: str,
        language: Optional[str] = None
    ) -> dict:
        """
        Transcribe with word-level timestamps

        Returns transcript with detailed timing info
        """
        if self.model is None:
            self.load_model()

        try:
            result = self.model.transcribe(
                audio_file_path,
                word_timestamps=True,
                language=language,
                fp16=False
            )

            return {
                "transcript": result["text"].strip(),
                "language": result.get("language", "unknown"),
                "segments": result.get("segments", [])
            }

        except Exception as e:
            logger.error(f"Timestamped transcription failed: {e}")
            raise


# Singleton instance
# Model loads once and stays in memory
voice_service = VoiceService(model_size="base")