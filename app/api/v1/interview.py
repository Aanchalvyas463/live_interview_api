from fastapi import APIRouter, HTTPException, BackgroundTasks, UploadFile, File, Form
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.services.interview_engine import InterviewEngine
from app.services.report_generator import ReportGenerator
from app.services.voice_service import voice_service
from app.utils.audio_utils import save_audio_file, delete_audio_file, get_audio_duration
from app.storage.session_store import SessionStore
from app.models.interview import InterviewSession
from app.models.report import InterviewReport
from app.services.tts_service import tts_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/interview/live", tags=["interview"])

# Initialize services (singleton pattern)
interview_engine = InterviewEngine()
report_generator = ReportGenerator()
session_store = SessionStore()

# ==================== REQUEST/RESPONSE MODELS ====================

class StartInterviewRequest(BaseModel):
    candidate_id: str = Field(..., description="Unique candidate identifier")
    job_id: str = Field(..., description="Job posting identifier")
    resume_data: Dict[str, Any] = Field(..., description="Parsed resume data")
    job_requirements: Dict[str, Any] = Field(..., description="Job requirements and skills")
    recruiter_questions: List[str] = Field(default=[], description="Custom questions from recruiter")

class StartInterviewResponse(BaseModel):
    session_id: str
    question: str
    audio_url: Optional[str] = None
    question_number: int
    total_questions: int
    message: str = "Interview started successfully"

class SubmitAnswerRequest(BaseModel):
    session_id: str = Field(..., description="Interview session ID")
    transcript: str = Field(..., description="Candidate's answer (from STT)")
    audio_url: Optional[str] = Field(None, description="Audio file URL (optional)")

class SubmitAnswerResponse(BaseModel):
    status: str
    next_question: Optional[str] = None
    audio_url: Optional[str] = None
    question_number: Optional[int] = None
    total_questions: Optional[int] = None
    message: Optional[str] = None

class NextQuestionRequest(BaseModel):
    session_id: str

class NextQuestionResponse(BaseModel):
    question: str
    audio_url: Optional[str] = None
    question_number: int
    total_questions: int

class RepeatQuestionRequest(BaseModel):
    session_id: str

class RepeatQuestionResponse(BaseModel):
    question: str
    audio_url: Optional[str] = None
    question_number: int

class FinishInterviewRequest(BaseModel):
    session_id: str
    reason: Optional[str] = Field("manual_finish", description="Reason for finishing")

class FinishInterviewResponse(BaseModel):
    status: str
    session_id: str
    message: str

class InterviewProgressResponse(BaseModel):
    total_questions: int
    questions_answered: int
    questions_remaining: int
    progress_percentage: float
    elapsed_minutes: float
    status: str

# ↓↓↓ NEW MODEL ADDED HERE ↓↓↓
class TranscribeResponse(BaseModel):
    transcript: str
    language: str
    duration_seconds: float
    audio_duration_seconds: float
    message: str = "Transcription successful"


# ==================== API ENDPOINTS ====================

@router.post("/start", response_model=StartInterviewResponse)
async def start_interview(request: StartInterviewRequest):
    """Start a new live interview session"""
    try:
        logger.info(f"Starting interview for candidate {request.candidate_id}")

        session, first_question = await interview_engine.start_interview(
            candidate_id=request.candidate_id,
            job_id=request.job_id,
            resume_data=request.resume_data,
            job_requirements=request.job_requirements,
            recruiter_questions=request.recruiter_questions
        )

        await session_store.save(session)
        logger.info(f"Session {session.session_id} saved")

        audio_url = await tts_service.generate_question_audio(
            question_text=first_question.text,
            question_number=1
        )

        return StartInterviewResponse(
            session_id=session.session_id,
            question=first_question.text,
            audio_url=audio_url,
            question_number=1,
            total_questions=len(session.questions)
        )

    except Exception as e:
        logger.error(f"Failed to start interview: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start interview: {str(e)}")


@router.post("/answer", response_model=SubmitAnswerResponse)
async def submit_answer(request: SubmitAnswerRequest):
    """Submit candidate's answer"""
    try:
        logger.info(f"Submitting answer for session {request.session_id}")

        session = await session_store.get(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        if await interview_engine.check_timeout(session):
            logger.warning(f"Session {session.session_id} timed out")
            session = await interview_engine.finish_interview(session, reason="timeout")
            await session_store.save(session)
            return SubmitAnswerResponse(
                status="timeout",
                message="Interview timed out. Generating partial report..."
            )

        session, next_question, action = await interview_engine.process_answer(
            session=session,
            answer_transcript=request.transcript
        )

        await session_store.save(session)
        logger.info(f"Session updated. Action: {action}")

        if action == "complete":
            return SubmitAnswerResponse(
                status="complete",
                message="Interview completed successfully! Generating report..."
            )
        elif action == "knockout":
            return SubmitAnswerResponse(
                status="knockout",
                message="Interview ended - knockout criteria not met"
            )
        else:
            audio_url = await tts_service.generate_question_audio(
                question_text=next_question.text,
                question_number=session.current_question_index + 1
            )
            message = "Follow-up question" if action == "followup" else "Next question"

            return SubmitAnswerResponse(
                status=action,
                next_question=next_question.text,
                audio_url=audio_url,
                question_number=session.current_question_index + 1,
                total_questions=len(session.questions),
                message=message
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to submit answer: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process answer: {str(e)}")


@router.post("/next", response_model=NextQuestionResponse)
async def get_next_question(request: NextQuestionRequest):
    try:
        session = await session_store.get(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Directly get current question from session
        next_q = session.current_question

        if not next_q:
            raise HTTPException(
                status_code=400,
                detail="No more questions - interview is complete"
            )

        return NextQuestionResponse(
            question=next_q.text,
            audio_url=await tts_service.generate_question_audio(
                question_text=next_q.text,
                question_number=session.current_question_index + 1
            ),
            question_number=session.current_question_index + 1,
            total_questions=len(session.questions)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get next question: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/repeat", response_model=RepeatQuestionResponse)
async def repeat_question(request: RepeatQuestionRequest):
    """Replay current question"""
    try:
        session = await session_store.get(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        current_q = await interview_engine.get_current_question(session)

        if not current_q:
            raise HTTPException(status_code=400, detail="No active question")

        audio_url = await tts_service.generate_question_audio(
            question_text=current_q.text,
            question_number=session.current_question_index + 1
        )

        return RepeatQuestionResponse(
            question=current_q.text,
            audio_url=audio_url,
            question_number=session.current_question_index + 1
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to repeat question: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/finish", response_model=FinishInterviewResponse)
async def finish_interview(
    request: FinishInterviewRequest,
    background_tasks: BackgroundTasks
):
    """Force finish interview"""
    try:
        session = await session_store.get(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        session = await interview_engine.finish_interview(
            session,
            reason=request.reason
        )
        await session_store.save(session)

        background_tasks.add_task(generate_and_store_report, session.session_id)

        return FinishInterviewResponse(
            status="finished",
            session_id=session.session_id,
            message="Interview finished. Report is being generated..."
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to finish interview: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/report", response_model=InterviewReport)
async def get_interview_report(session_id: str):
    """Get final interview report"""
    try:
        report = await session_store.get_report(session_id)

        if report:
            logger.info(f"Returning cached report for {session_id}")
            return report

        logger.info(f"Generating report on-demand for {session_id}")
        session = await session_store.get(session_id)

        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        report = await report_generator.generate_report(session)
        await session_store.save_report(session_id, report)

        return report

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/progress", response_model=InterviewProgressResponse)
async def get_interview_progress(session_id: str):
    """Get current interview progress"""
    try:
        session = await session_store.get(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        progress = await interview_engine.get_interview_progress(session)

        return InterviewProgressResponse(**progress)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get progress: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ↓↓↓ TRANSCRIBE ENDPOINT - PASTE HERE (Before Background Tasks) ↓↓↓

@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file MP3, WAV, WEBM, MP4"),
    language: Optional[str] = Form(None, description="Language: en, hi, or leave empty for auto")
):
    """
    Transcribe audio file to text using Whisper

    How to use:
    Step 1 → Upload audio file here → Get transcript
    Step 2 → Use transcript in /answer endpoint

    Supported formats: MP3, WAV, WEBM, MP4, OGG, M4A
    Max size: 25MB
    """

    temp_file_path = None

    try:
        logger.info(f"Transcribe request. File: {audio.filename}")

        # Step 1: Save audio to temp file
        temp_file_path = await save_audio_file(audio)

        # Step 2: Get audio duration
        audio_duration = get_audio_duration(temp_file_path)
        logger.info(f"Audio duration: {audio_duration}s")

        # Step 3: Transcribe using Whisper
        logger.info("Starting Whisper transcription...")
        result = await voice_service.transcribe(
            audio_file_path=temp_file_path,
            language=language if language != "auto" else None
        )

        transcript = result["transcript"]
        detected_language = result["language"]
        processing_time = result["duration"]

        # Validate transcript is not empty
        if not transcript:
            raise HTTPException(
                status_code=422,
                detail="Could not transcribe audio. Please speak clearly and try again."
            )

        logger.info(f"Transcription done: {transcript[:80]}...")

        return TranscribeResponse(
            transcript=transcript,
            language=detected_language,
            duration_seconds=round(processing_time, 2),
            audio_duration_seconds=audio_duration,
            message="Transcription successful"
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {str(e)}"
        )

    finally:
        # Always cleanup temp file
        if temp_file_path:
            delete_audio_file(temp_file_path)


# ==================== BACKGROUND TASKS ====================

async def generate_and_store_report(session_id: str):
    """Background task to generate and store report"""
    try:
        logger.info(f"Background: Generating report for {session_id}")

        session = await session_store.get(session_id)
        if not session:
            logger.error(f"Session {session_id} not found")
            return

        report = await report_generator.generate_report(session)
        await session_store.save_report(session_id, report)

        logger.info(f"Background: Report saved for {session_id}")

    except Exception as e:
        logger.error(f"Background: Failed for {session_id}: {str(e)}")


class TTSTestRequest(BaseModel):
    text: str
    voice: Optional[str] = "af_sarah"
    speed: Optional[float] = 1.0

@router.post("/tts/test")
async def test_tts(request: TTSTestRequest):
    """
    Test TTS endpoint
    Generate audio for any text
    """
    try:
        result = await tts_service.text_to_speech(
            text=request.text,
            voice=request.voice,
            speed=request.speed
        )
        return {
            "status": "success",
            "audio_url": result["audio_url"],
            "audio_duration_seconds": result["audio_duration_seconds"],
            "processing_time_seconds": result["duration_seconds"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tts/voices")
async def get_voices():
    """Get all available TTS voices"""
    return {
        "voices": tts_service.get_available_voices(),
        "default": "af_sarah"
    }