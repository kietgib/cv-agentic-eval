"""Request cho /agent."""

from typing import Literal

from pydantic import Field

from app.schemas.base import ApiRequest


class ChatMessage(ApiRequest):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=4000)


class AskRequest(ApiRequest):
    question: str = Field(..., min_length=1, max_length=1000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
