"""Voice command helpers.

Microphone capture, speech recognition and wake-word detection belong on the
user's device. This module accepts only recognized text and never records audio.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


_WAKE_RE = re.compile(r"^\s*iris(?:\b|[,.:!?])\s*[,.:!?-]*\s*", re.IGNORECASE)


@dataclass(frozen=True)
class WakeResult:
    detected: bool
    command: str


def detect_wake_word(transcript: str) -> WakeResult:
    """Detect IRIS only at the start of a recognized utterance."""
    cleaned = transcript.strip()
    match = _WAKE_RE.match(cleaned)
    if not match:
        return WakeResult(detected=False, command="")
    return WakeResult(detected=True, command=cleaned[match.end():].strip())


def clean_voice_command(transcript: str) -> str:
    """Remove a leading wake word, if present, and normalize whitespace."""
    result = detect_wake_word(transcript)
    value = result.command if result.detected else transcript
    return re.sub(r"\s+", " ", value).strip()
