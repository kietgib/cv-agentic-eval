"""Công cụ tra cứu, lọc, tìm kiếm và trích xuất bằng chứng từ CV (đã ẩn danh PII)."""

from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.core.errors import NotFoundError
from app.repositories import application_repository, cv_repository
from app.schemas.cv import HardFilterRequest, SearchRequest
from app.services.search import filter_candidates_hard, search_candidates


def list_cvs(
    parse_status: str | None = None,
    limit: Annotated[int, Field(ge=1, le=100)] = 50,
) -> list[dict]:
    """Liệt kê tất cả CV đã upload (kể cả chưa parse, failed, needs_ocr) mới nhất."""
    rows = cv_repository.list_recent(limit)
    keep = ("id", "parse_status", "years_experience", "location", "created_at")
    items = [{key: row[key] for key in keep if key in row} for row in rows]
    if parse_status:
        target = parse_status.strip().lower()
        items = [item for item in items if (item.get("parse_status") or "").lower() == target]
    return items


def search_cvs(
    query: Annotated[str, Field(min_length=2, max_length=500, description="Kỹ năng, công nghệ, vai trò")],
    min_years_experience: Annotated[float | None, Field(ge=0, le=50)] = None,
    location: str | None = None,
    limit: Annotated[int, Field(ge=1, le=10)] = 5,
) -> list[dict]:
    """Tìm ứng viên theo nội dung CV (full-text và ngữ nghĩa)."""
    request = SearchRequest(query=query, min_years_experience=min_years_experience, location=location, limit=limit)
    return [{key: value for key, value in row.items() if key != "score"} for row in search_candidates(request)]


def filter_cvs(
    required_skills: list[str] | None = None,
    min_years_experience: Annotated[float | None, Field(ge=0, le=50)] = None,
    location: str | None = None,
    limit: Annotated[int, Field(ge=1, le=20)] = 10,
) -> list[dict]:
    """Lọc cứng ứng viên theo kỹ năng bắt buộc, số năm kinh nghiệm, địa điểm."""
    criteria = HardFilterRequest(
        required_skills=required_skills or [],
        min_years_experience=min_years_experience,
        location=location,
        limit=limit,
    )
    keep = ("id", "years_experience", "location", "skills", "summary")
    return [{key: row[key] for key in keep} for row in filter_candidates_hard(criteria)]


def get_candidate(cv_id: UUID) -> dict:
    """Xem hồ sơ đã ẩn danh của một ứng viên: kỹ năng, kinh nghiệm, dự án, học vấn."""
    row = cv_repository.get_profile(cv_id)
    if not row:
        raise NotFoundError("Không tìm thấy hồ sơ")
    parsed = row.pop("parsed_json", None) or {}
    if row["parse_status"] != "parsed":
        return {**row, "note": f"CV đang ở trạng thái '{row['parse_status']}', chưa có nội dung phân tích"}
    keys = ("summary", "experiences", "projects", "education", "certifications", "languages")
    return {**row, **{key: parsed.get(key) for key in keys}}


def get_candidate_applications(cv_id: UUID) -> list[dict]:
    """Xem các vị trí mà một ứng viên đã nộp đơn kèm trạng thái và điểm (đã ẩn PII)."""
    rows = application_repository.list_for_cv(cv_id)
    keep = ("jd_id", "title", "status", "total_score", "band")
    return [{key: row[key] for key in keep if key in row} for row in rows]


def search_cv_evidence(
    cv_id: UUID,
    keyword: Annotated[
        str,
        Field(min_length=2, max_length=100, description="Từ khoá kỹ năng hoặc kinh nghiệm cần kiểm chứng"),
    ],
    max_snippets: Annotated[int, Field(ge=1, le=10)] = 5,
) -> dict:
    """Tìm các đoạn trích nguyên văn trong CV đã ẩn danh chứa từ khoá cần kiểm chứng."""
    rows = cv_repository.get_for_screening([cv_id], 1)
    if not rows or rows[0]["parse_status"] != "parsed":
        raise NotFoundError("Không tìm thấy CV đã phân tích")
    masked_text = rows[0].get("masked_text") or ""
    kw_lower = keyword.strip().lower()
    snippets: list[str] = []
    for line in masked_text.splitlines():
        stripped = line.strip()
        if stripped and kw_lower in stripped.lower():
            snippets.append(stripped[:260])
            if len(snippets) >= max_snippets:
                break
    return {
        "cv_id": str(cv_id),
        "keyword": keyword,
        "total_matches": len(snippets),
        "snippets": snippets,
    }
