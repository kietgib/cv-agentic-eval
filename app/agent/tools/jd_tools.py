"""Công cụ đọc thông tin JD, danh sách ứng tuyển và thống kê."""

from app.core.errors import NotFoundError
from app.repositories import application_repository, jd_repository


def list_jds() -> list[dict]:
    """Liệt kê các mô tả công việc (JD) đang có, kèm jd_id."""
    return jd_repository.list_all()


def get_jd(jd_id: str) -> dict:
    """Xem yêu cầu và rubric của một JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    return found[1].model_dump(exclude={"schema_version"})


def list_applicants(jd_id: str) -> list[dict]:
    """Ai đã nộp đơn vào một vị trí (chỉ cv_id, trạng thái và điểm, không có thông tin liên hệ)."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    keep = ("cv_id", "status", "parse_status", "total_score", "band")
    return [{key: row[key] for key in keep} for row in application_repository.list_for_job(found[0])]


def get_stats() -> dict:
    """Thống kê: số đơn và phân loại điểm theo vị trí, số đơn 14 ngày gần đây."""
    data = application_repository.stats()
    return {"jobs": data["jobs"], "by_day": [row for row in data["by_day"] if row["applications"]]}
