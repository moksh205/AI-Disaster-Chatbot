from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1200)
    language: str = Field(default="en", pattern="^(en|hi)$")
    location: str | None = Field(default=None, max_length=80)


class EmergencyRequest(BaseModel):
    language: str = Field(default="en", pattern="^(en|hi)$")
    location: str | None = Field(default=None, max_length=80)
    disaster_type: str | None = Field(default=None, max_length=40)


class ChatResponse(BaseModel):
    intent: str
    confidence: float
    emergency: bool
    language: str
    response: str
    actions: list[str]
    alerts: list[dict[str, Any]]
    disaster: str | None = None
    engine: str = "unknown"


class DisasterInfoResponse(BaseModel):
    disasters: dict[str, Any]
