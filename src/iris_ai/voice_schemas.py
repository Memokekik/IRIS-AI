"""Validated request and response models for the voice gateway."""
from pydantic import BaseModel, Field


class WakeWordRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=2000)


class WakeWordResponse(BaseModel):
    detected: bool
    command: str
    wake_word: str = "IRIS"
    audio_recorded: bool = False


class VoiceCommandRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(default=None, max_length=128)


class VoiceCommandResponse(BaseModel):
    reply: str
    conversation_id: str
    provider: str
    speech_output_supported_by_client: bool = True
    audio_recorded_by_server: bool = False
