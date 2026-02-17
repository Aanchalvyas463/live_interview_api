import os
import uuid
import tempfile
from pathlib import Path
from fastapi import UploadFile, HTTPException
import logging

logger = logging.getLogger(__name__)

# Supported audio formats
SUPPORTED_FORMATS = [
    "audio/mpeg",          # MP3
    "audio/wav",           # WAV
    "audio/wave",          # WAV alternative
    "audio/webm",          # WEBM (browser recording)
    "audio/mp4",           # MP4
    "audio/ogg",           # OGG
    "audio/x-m4a",         # M4A
    "video/webm",          # WEBM video (browser)
]

SUPPORTED_EXTENSIONS = [
    ".mp3", ".wav", ".webm",
    ".mp4", ".ogg", ".m4a", ".flac"
]

# Max file size: 25MB
MAX_FILE_SIZE = 25 * 1024 * 1024

# Temp folder for audio files
TEMP_DIR = Path(tempfile.gettempdir()) / "interview_audio"


def ensure_temp_dir():
    """Create temp directory if not exists"""
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    return TEMP_DIR


async def save_audio_file(audio_file: UploadFile) -> str:
    """
    Save uploaded audio file to temp directory

    Args:
        audio_file: Uploaded audio file from FastAPI

    Returns:
        Path to saved file

    Raises:
        HTTPException: If file is invalid
    """

    # Validate file exists
    if not audio_file:
        raise HTTPException(
            status_code=400,
            detail="No audio file provided"
        )

    # Validate file format
    content_type = audio_file.content_type or ""
    filename = audio_file.filename or ""
    file_ext = Path(filename).suffix.lower()

    logger.info(f"Received audio file: {filename}, type: {content_type}")

    # Check content type OR extension
    is_valid_type = content_type in SUPPORTED_FORMATS
    is_valid_ext = file_ext in SUPPORTED_EXTENSIONS

    if not is_valid_type and not is_valid_ext:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format: {content_type}. Supported: MP3, WAV, WEBM, MP4, OGG, M4A"
        )

    # Read file content
    content = await audio_file.read()

    # Validate file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: 25MB"
        )

    if len(content) == 0:
        raise HTTPException(
            status_code=400,
            detail="Audio file is empty"
        )

    # Determine extension
    if file_ext in SUPPORTED_EXTENSIONS:
        ext = file_ext
    elif "webm" in content_type:
        ext = ".webm"
    elif "mp4" in content_type:
        ext = ".mp4"
    elif "ogg" in content_type:
        ext = ".ogg"
    else:
        ext = ".wav"

    # Save to temp file
    ensure_temp_dir()
    temp_filename = f"{uuid.uuid4()}{ext}"
    temp_path = TEMP_DIR / temp_filename

    with open(temp_path, "wb") as f:
        f.write(content)

    logger.info(f"Audio saved to: {temp_path} ({len(content)} bytes)")

    return str(temp_path)


def delete_audio_file(file_path: str):
    """
    Delete temp audio file after processing

    Args:
        file_path: Path to audio file
    """
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted temp file: {file_path}")
    except Exception as e:
        logger.warning(f"Could not delete temp file {file_path}: {e}")


def get_audio_duration(file_path: str) -> float:
    """
    Get audio duration in seconds

    Args:
        file_path: Path to audio file

    Returns:
        Duration in seconds
    """
    try:
        import whisper
        audio = whisper.load_audio(file_path)
        duration = len(audio) / whisper.audio.SAMPLE_RATE
        return round(duration, 2)
    except Exception as e:
        logger.warning(f"Could not get audio duration: {e}")
        return 0.0