"""Evaluation endpoints (exact contract required by the evaluation system).

POST /api/eval/conversations
  Body: {"awb": "...", "tms_api_key": "..."}
  Returns: {"conversation_id": "...", "messages": [{"text": "..."}]}

POST /api/eval/conversations/{id}/messages
  Body: {"text": "..."}
  Returns: {"messages": [{"text": "..."}]}

POST /api/eval/conversations/{id}/voice
  Body: multipart form with "audio_file" and optional "language"
  Returns: {"messages": [{"text": "...", "audio_base64": "..."}], "transcript": "..."}
"""

from fastapi import APIRouter, HTTPException, Body, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

from ...agents.orchestrator import orchestrator
from ...integrations.tms import TmsClient, TmsError
from ...integrations.gnani import GnaniSTTClient, GnaniTTSClient, GnaniError
from ...database import crud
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


class StartConversationRequest(BaseModel):
    awb: str
    tms_api_key: str


class MessageRequest(BaseModel):
    text: str


@router.post("/conversations")
def start_conversation(req: StartConversationRequest):
    """Start a conversation for a shipment's NDR using the supplied TMS key."""
    if req.tms_api_key != settings.tms_api_key:
        raise HTTPException(status_code=401, detail="Invalid TMS API key")
    try:
        client = TmsClient(api_key=req.tms_api_key)
        shipment = client.get_ndr_by_awb(req.awb)
    except TmsError as exc:
        raise HTTPException(status_code=502, detail=f"TMS error: {exc}")

    def _first_item(obj):
        if isinstance(obj, list):
            return _first_item(obj[0]) if obj else {}
        if isinstance(obj, dict):
            if "data" in obj:
                return _first_item(obj["data"])
            return obj
        return {}

    data = _first_item(shipment)

    if not data or not isinstance(data, dict) or not data.get("awb"):
        raise HTTPException(status_code=404, detail="Shipment not found in TMS")

    crud.upsert_ndr_event(data)

    result = orchestrator.start_conversation(req.awb)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return {
        "conversation_id": result["conversation_id"],
        "messages": result["messages"],
    }


@router.post("/conversations/{conversation_id}/messages")
def send_customer_message(
    conversation_id: str, req: MessageRequest = Body(...)
):
    """Deliver one customer message and return the agent's replies."""
    result = orchestrator.handle_customer_message(conversation_id, req.text)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return {"messages": result["messages"]}


@router.post("/conversations/{conversation_id}/voice")
async def send_customer_voice(
    conversation_id: str,
    audio_file: UploadFile = File(...),
    language: Optional[str] = Form(None),
) -> Dict[str, Any]:
    """Deliver a customer voice message: STT -> process -> TTS.

    Returns transcript, agent text reply, and base64-encoded audio.
    """
    if not _stt().api_key or not _tts().api_key:
        raise HTTPException(
            status_code=503,
            detail="GNANI_API_KEY not configured for STT/TTS",
        )

    # Step 1: STT - transcribe customer audio
    try:
        contents = await audio_file.read()
        stt_result = _stt().transcribe_bytes(
            audio_bytes=contents,
            filename=audio_file.filename or "audio.wav",
            language=language,
        )
    except GnaniError as exc:
        raise HTTPException(status_code=502, detail=f"STT error: {exc}")

    transcript = stt_result.get("transcript", "")
    detected_lang = stt_result.get("language", language or "en")

    if not transcript:
        return {
            "messages": [{"text": "I couldn't hear you clearly. Could you please repeat?", "audio_base64": ""}],
            "transcript": "",
            "detected_language": detected_lang,
            "stt_error": "empty transcript",
        }

    # Step 2: Process through orchestrator
    result = orchestrator.handle_customer_message(conversation_id, transcript)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    agent_text = result.get("messages", [{}])[-1].get("text", "")

    # Step 3: TTS - generate audio for agent reply
    audio_base64 = ""
    try:
        tts_result = _tts().synthesize(
            text=agent_text,
            language=detected_lang,
        )
        audio_base64 = tts_result.get("audio_base64", "")
    except GnaniError as exc:
        # TTS failure shouldn't break the text conversation
        pass

    return {
        "messages": [{"text": agent_text, "audio_base64": audio_base64}],
        "transcript": transcript,
        "detected_language": detected_lang,
        "stage": result.get("stage"),
        "outcome": result.get("outcome"),
        "tms_write_status": result.get("tms_write_status"),
    }
