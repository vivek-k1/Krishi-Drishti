"""Sarvam Saaras V4 transcription and Bulbul V4 Flash speech."""

from __future__ import annotations

import os

import httpx

SARVAM = "https://api.sarvam.ai"


def sarvam_configured() -> bool:
    return bool(os.getenv("SARVAM_API_KEY"))


def transcribe(audio: bytes, filename: str = "query.webm") -> str:
    key = os.getenv("SARVAM_API_KEY", "")
    if not key:
        raise RuntimeError("SARVAM_API_KEY is not set")
    with httpx.Client(timeout=40.0) as client:
        response = client.post(
            f"{SARVAM}/speech-to-text",
            headers={"api-subscription-key": key},
            data={"model": "saaras:v4", "mode": "codemix", "language_code": "hi-IN"},
            files={"file": (filename, audio, "audio/webm")},
        )
        response.raise_for_status()
        body = response.json()
    return body.get("transcript") or body.get("text") or ""


def synthesize(text: str, language: str = "hi") -> str | None:
    key = os.getenv("SARVAM_API_KEY", "")
    if not key:
        return None
    spoken = text[:350]
    lang = "hi-IN" if language.startswith("hi") else "en-IN"
    speaker = "aparna_hi_customer" if lang == "hi-IN" else "shubh_enhi_ads"
    with httpx.Client(timeout=40.0) as client:
        response = client.post(
            f"{SARVAM}/text-to-speech",
            headers={"api-subscription-key": key, "content-type": "application/json"},
            json={
                "text": spoken,
                "language_code": lang,
                "model": "bulbul:v4-flash",
                "speaker": speaker,
            },
        )
        response.raise_for_status()
        body = response.json()
    audios = body.get("audios") or []
    return audios[0] if audios else None
