"""Gnani AI integrations: Speech-to-Text and Text-to-Speech.

Uses the official Gnani/Vachana API specifications:
- STT: POST https://api.vachana.ai/stt/v3  (form: audio_file, model, language_code)
- TTS: POST https://api.vachana.ai/api/v1/tts/inference  (JSON: text, voice, model, language, audio_config)

Authentication: X-API-Key-ID header with GNANI_API_KEY.

All functions raise GnaniError on failure; callers must handle gracefully
without breaking text conversations.
"""

from __future__ import annotations

import base64
import os
import tempfile
from typing import Optional, Dict, Any, Tuple
import httpx

from ..config import settings


class GnaniError(Exception):
    """Raised when a Gnani API call fails."""


# ---------------------------------------------------------------------------
# Speech-to-Text
# ---------------------------------------------------------------------------

STT_LANGUAGE_MAP = {
    "en": "en-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "hinglish": "indic-auto",  # auto-detect for code-mixed
}


class GnaniSTTClient:
    """Client for Gnani Speech-to-Text (Prisma v3.0 / v2.5)."""

    def __init__(self) -> None:
        self.api_key = settings.gnani_api_key
        self.base_url = (settings.gnani_base_url or "https://api.vachana.ai").rstrip("/")
        self.endpoint = f"{self.base_url}/stt/v3"
        self.model = settings.gnani_stt_model or "prisma-v3.0"
        self._client = httpx.Client(timeout=httpx.Timeout(60.0))

    def transcribe_file(
        self,
        audio_path: str,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Transcribe an audio file (WAV, MP3, OGG, FLAC, AAC, M4A, max 30s).

        Returns a dict with: transcript, language, detected_language, model,
        status, and raw response.
        """
        if not self.api_key:
            raise GnaniError("GNANI_API_KEY is not configured")

        lang_code = STT_LANGUAGE_MAP.get(language or "en", "indic-auto")
        if language == "hinglish":
            lang_code = "indic-auto"

        try:
            with open(audio_path, "rb") as f:
                files = {"audio_file": (os.path.basename(audio_path), f, "audio/wav")}
                data = {
                    "model": self.model,
                    "language_code": lang_code,
                }
                headers = {"X-API-Key-ID": self.api_key}
                resp = self._client.post(
                    self.endpoint,
                    headers=headers,
                    files=files,
                    data=data,
                )
        except FileNotFoundError:
            raise GnaniError(f"Audio file not found: {audio_path}")
        except requests.exceptions.RequestException as exc:
            raise GnaniError(f"STT request failed: {exc}")

        if resp.status_code != 200:
            raise GnaniError(f"STT API returned {resp.status_code}: {resp.text[:200]}")

        result = resp.json()
        return {
            "transcript": result.get("transcript", ""),
            "language": result.get("detected_language_code") or language or "en",
            "model": result.get("model", self.model),
            "status": "success",
            "raw": result,
        }

    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Transcribe raw audio bytes."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name
        try:
            return self.transcribe_file(tmp_path, language=language)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Text-to-Speech
# ---------------------------------------------------------------------------

TTS_VOICE_BY_LANGUAGE = {
    "en": "Shivani",
    "hi": "Shivani",
    "ta": "Shivani",
    "hinglish": "Shivani",
}

TTS_LANGUAGE_CODE = {
    "en": "en-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "hinglish": "en-IN",
}


class GnaniTTSClient:
    """Client for Gnani Text-to-Speech (Timbre v3.0 / v2.5)."""

    def __init__(self) -> None:
        self.api_key = settings.gnani_api_key
        self.base_url = (settings.gnani_base_url or "https://api.vachana.ai").rstrip("/")
        self.endpoint = f"{self.base_url}/api/v1/tts/inference"
        self.model = settings.gnani_tts_model or "timbre-v3.0"
        self.default_voice = settings.gnani_tts_voice or "Shivani"
        self._client = httpx.Client(timeout=httpx.Timeout(60.0))

    def synthesize(
        self,
        text: str,
        language: Optional[str] = None,
        voice: Optional[str] = None,
        output_format: str = "wav",
    ) -> Dict[str, Any]:
        """Synthesize speech from text.

        Returns a dict with: audio_base64, format, status, and raw info.
        """
        if not self.api_key:
            raise GnaniError("GNANI_API_KEY is not configured")

        lang = language or "en"
        lang_code = TTS_LANGUAGE_CODE.get(lang, "en-IN")
        tts_voice = voice or TTS_VOICE_BY_LANGUAGE.get(lang, self.default_voice)

        payload: Dict[str, Any] = {
            "text": text,
            "voice": tts_voice,
            "model": self.model,
            "language": lang_code,
            "audio_config": {
                "sample_rate": 48000,
                "encoding": "linear_pcm",
                "container": output_format,
            },
        }

        try:
            headers = {
                "Content-Type": "application/json",
                "X-API-Key-ID": self.api_key,
            }
            resp = self._client.post(
                self.endpoint,
                headers=headers,
                json=payload,
            )
        except httpx.RequestError as exc:
            raise GnaniError(f"TTS request failed: {exc}")

        if resp.status_code != 200:
            raise GnaniError(f"TTS API returned {resp.status_code}: {resp.text[:200]}")

        audio_bytes = resp.content
        return {
            "audio_base64": base64.b64encode(audio_bytes).decode("ascii"),
            "format": output_format,
            "language": lang_code,
            "voice": tts_voice,
            "model": self.model,
            "status": "success",
            "size_bytes": len(audio_bytes),
        }
