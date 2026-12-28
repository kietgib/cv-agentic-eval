"""Request/response của API CV."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.base import ApiRequest


class CVUploadResponse(BaseModel):
    duplicate: bool
    cv_id: UUID
    sha256_hash: str
    r2_object_key: str
    parse_status: str
    created_at: datetime


class HardFilterRequest(ApiRequest):
    min_years_experience: float | None = Field(default=None, ge=0.0, le=50.0)
    location: str | None = None
    include_remote: bool = False
    required_skills: list[str] = Field(default_factory=list)
    skill_match_mode: Literal["all", "any"] = "all"
    limit: int = Field(default=20, ge=1, le=100)


class SearchRequest(ApiRequest):
    query: str = Field(..., min_length=2, max_length=500)
    min_years_experience: float | None = Field(default=None, ge=0.0, le=50.0)
    location: str | None = None
    limit: int = Field(default=10, ge=1, le=50)
