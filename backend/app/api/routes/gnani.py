"""Gnani AI API routes: Speech-to-Text and Text-to-Speech."""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, Dict, Any

from ...integrations.gnani import GnaniSTTClient, GnaniTTSClient, GnaniError
from ...config import settings

router = APIRouter()

_stt_client: Optional[GnaniSTTClient] = None
_tts_client: Optional[GnaniTTSClient] = None


def _stt() -> GnaniSTTClient:
    global _stt_client
    if _stt_client is None:
        _stt_client = GnaniSTTClient()
    return _stt_client


def _tts() -> GnaniTTSClient:
    global _tts_client
    if _tts_client is None:
        _tts_client = GnaniTTSClient()
    return _tts_client


class TTSRequest(BaseModel):
    text: str
    language: Optional[str] = "en"
    voice: Optional[str] = None
    output_format: Optional[str] = "wav"


@router.post("/gnani/stt")
async def speech_to_text(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(None),
) -> Dict[str, Any]:
    """Transcribe an uploaded audio file using Gnani STT.

    Returns the transcript and detected language. On failure, returns an
    error status without breaking the conversation.
    """
    if not settings.gnani_api_key:
        raise HTTPException(
            status_code=503,
            detail="GNANI_API_KEY not configured",
        )
    try:
        contents = await audio.read()
        result = _stt().transcribe_bytes(
            audio_bytes=contents,
            filename=audio.filename or "audio.wav",
            language=language,
        )
        return result
    except GnaniError as exc:
        return {
            "transcript": "",
            "language": language or "en",
            "status": "error",
            "error": str(exc),
        }
    except Exception as exc:  # pragma: no cover
        return {
            "transcript": "",
            "language": language or "en",
            "status": "error",
            "error": f"Unexpected error: {exc}",
        }


@router.post("/gnani/tts")
async def text_to_speech(req: TTSRequest) -> Dict[str, Any]:
    """Synthesize speech from text using Gnani TTS.

    Returns base64-encoded audio that the frontend can play.
    On failure, returns an error status without breaking text conversations.
    """
    if not settings.gnani_api_key:
        raise HTTPException(
            status_code=503,
            detail="GNANI_API_KEY not configured",
        )
    try:
        result = _tts().synthesize(
            text=req.text,
            language=req.language,
            voice=req.voice,
            output_format=req.output_format,
        )
        return result
    except GnaniError as exc:
        return {
            "audio_base64": "",
            "format": req.output_format,
            "language": req.language,
            "status": "error",
            "error": str(exc),
        }
    except Exception as exc:  # pragma: no cover
        return {
            "audio_base64": "",
            "format": req.output_format,
            "language": req.language,
            "status": "error",
            "error": f"Unexpected error: {exc}",
        }


@router.get("/gnani/status")
def gnani_status() -> Dict[str, Any]:
    """Report whether Gnani services are configured."""
    return {
        "gnani_configured": bool(settings.gnani_api_key),
        "llm_provider": settings.llm_provider,
        "gnani_llm_model": settings.gnani_llm_model,
        "gnani_stt_model": settings.gnani_stt_model,
        "gnani_tts_model": settings.gnani_tts_model,
    }
