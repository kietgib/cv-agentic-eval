"""Request cho tin tuyển dụng và đơn ứng tuyển."""

from typing import Literal

from pydantic import Field

from app.schemas.base import ApiRequest
from contracts.schemas import JobDescription, RubricCriterion


class RubricCriterionRequest(RubricCriterion, ApiRequest):
    pass


class JobDescriptionRequest(JobDescription, ApiRequest):
    """Contract JobDescription, thêm chuẩn hoá cho dữ liệu nhận từ HTTP."""

    rubric: list[RubricCriterionRequest]


class PostingUpdate(ApiRequest):
    description: str = Field(default="", max_length=10000)
    benefits: str = Field(default="", max_length=5000)
    status: Literal["draft", "open", "closed"]


class ApplicationStatusUpdate(ApiRequest):
    status: Literal["new", "screening", "interview", "rejected", "hired"]
