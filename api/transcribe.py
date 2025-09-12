import logging
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from api.depends import verify_auth
from asr.service import asr_service

# enable this to see the logs in terminal
# logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

transcribe_router = APIRouter(prefix="/transcribe")

@transcribe_router.post("")
async def transcribe(
        audio_file: UploadFile = File(...),
        language: str = "zh-TW",
        _: dict[str, Any] = Depends(verify_auth),
):
    """
    Transcribe audio file using VolcEngine ASR

    Args:
        audio_file: Audio file upload
        language: Language of the transcription, now support "zh-TW" and "zh-CN"

    Returns:
        JSON response with transcribed text
    """
    try:
        # Read audio data first
        audio_data = await audio_file.read()

        if not audio_data:
            raise HTTPException(status_code=400, detail="Empty audio file")

        logger.info(
            f"Processing audio file: {audio_file.filename}, content_type: {audio_file.content_type}, size: {len(audio_data)} bytes"
        )
        # Transcribe using VolcEngine ASR
        transcription_result = await asr_service.transcribe(audio_data,
                                                            language=language)

        logger.info(
            f"Transcription completed: {transcription_result[:100]}...")

        return JSONResponse(content={
            "text": transcription_result,
            "status": "success"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500,
                            detail=f"Transcription failed: {str(e)}")
