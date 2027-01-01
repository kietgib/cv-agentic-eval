from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RubricCriterion(BaseModel):
    criterion_id: str = Field(..., description="Ví dụ: backend_python, sql_perf")
    name: str
    weight: float = Field(..., gt=0, le=100, description="Tổng weight của JD = 100")
    must_have: bool = False
    description: str


class JobDescription(BaseModel):
    schema_version: str = "1.0"
    jd_id: str
    title: str
    location: str
    work_mode: Literal["onsite", "hybrid", "remote"]
    min_years_exp: float = Field(..., ge=0)
    must_have_skills: list[str]
    nice_to_have_skills: list[str] = Field(default_factory=list)
    rubric: list[RubricCriterion]


class CVProfile(BaseModel):
    """Hồ sơ rút gọn trao đổi giữa các dịch vụ. Schema trích xuất nội bộ: app/schemas/parsed_cv.py."""

    schema_version: str = "1.0"
    cv_id: str
    sha256_hash: str = Field(..., min_length=64, max_length=64)
    pii_masked: bool = True
    years_experience: float = Field(..., ge=0)
    location: str | None = None
    education_level: str | None = None
    skills: list[str] = Field(default_factory=list)
    summary: str
    experience_items: list[str] = Field(default_factory=list)


class CriterionScore(BaseModel):
    criterion_id: str
    raw_score: float = Field(..., ge=0, le=10)
    weighted_score: float = Field(..., ge=0, le=100)
    evidence_snippet: str = Field(
        ..., description="Trích dẫn nguyên văn từ masked_text của CV"
    )
    grounding_verified: bool = Field(
        default=False,
        description="Backend tự xác minh evidence_snippet có tồn tại trong masked_text",
    )


class ScoringResult(BaseModel):
    schema_version: str = "1.0"
    jd_id: str
    cv_id: str
    prompt_version: str
    model_id: str
    hard_filter_passed: bool
    criterion_scores: list[CriterionScore]
    gaps: list[str] = Field(default_factory=list)
    total_score: float = Field(..., ge=0, le=100)
    band: Literal["shortlist", "borderline", "below_threshold"]
    scored_at: datetime


class EvaluationJobPayload(BaseModel):
    schema_version: str = "1.0"
    job_id: str
    idempotency_key: str = Field(
        ..., description="Ghép từ jd_id + cv_sha256 + prompt_version + model_id"
    )
    jd_id: str
    s3_golden_key: str = Field(..., description="Đường dẫn file CV chuẩn trên S3")
    prompt_version: str
    model_id: str
    attempt: int = Field(default=1, ge=1)
