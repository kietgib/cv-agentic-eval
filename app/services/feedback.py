"""HR báo ghép sai/đúng; dữ liệu này được ẩn danh rồi đưa vào golden set của DEV."""

from app.core.errors import NotFoundError
from app.repositories import cv_repository, feedback_repository, jd_repository
from app.schemas.screening import FeedbackRequest


def record_feedback(request: FeedbackRequest) -> dict:
    found = jd_repository.get(request.jd_id)
    if not found or not cv_repository.get_object_key(request.cv_id):
        raise NotFoundError("Không tìm thấy JD hoặc CV")
    feedback_id = feedback_repository.add(found[0], request.cv_id, request.verdict, request.note)
    return {"feedback_id": str(feedback_id)}
