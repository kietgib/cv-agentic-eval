"""Request/response cho /screen và /feedback."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.base import ApiRequest


class ScreenRequest(ApiRequest):
    jd_id: str = Field(..., min_length=1, description="jd_code đã tạo bằng POST /jds")
    cv_ids: list[UUID] | None = Field(default=None, max_length=20)
    limit: int = Field(default=5, ge=1, le=20)
    force: bool = False


class FeedbackRequest(ApiRequest):
    jd_id: str
    cv_id: UUID
    verdict: Literal["bad_match", "good_match"] = "bad_match"
    note: str = Field(default="", max_length=1000)
