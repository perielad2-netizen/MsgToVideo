"""Request/response schemas."""
from typing import Literal
from pydantic import BaseModel, Field

VibeType = Literal[
    "romantic", "angry", "comedy", "action", "bloopers", "horror",
    "thriller", "cartoon", "dramatic", "sci-fi",
]

VoiceType = Literal["male", "female"]


class GenerateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=100)  # ~4 sec of speech
    vibe: VibeType
    voice: VoiceType = Field(default="male", description="TTS voice: male or female")
    duration_sec: int = Field(default=4, ge=4, le=4)  # Sora minimum; we use full 4 sec


class GenerateResponse(BaseModel):
    job_id: str


class StatusResponse(BaseModel):
    job_id: str
    status: Literal["queued", "running", "done", "error"]
    video_url: str | None = None
    error: str | None = None
