"""Công cụ của trợ lý. Dùng chung cho agent loop và MCP server.

Tên tham số, kiểu và docstring của mỗi hàm chính là schema gửi cho LLM.
Công cụ chỉ đọc dữ liệu (screen_candidates ghi cache điểm); không có công cụ sửa hay xoá CV/JD.
"""

import json
import logging
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from pydantic import Field, TypeAdapter, ValidationError

from app.core.errors import NotFoundError
from app.repositories import application_repository, cv_repository, jd_repository, score_repository
from app.schemas.cv import HardFilterRequest, SearchRequest
from app.schemas.screening import ScreenRequest
from app.services.screening import screen
from app.services.search import filter_candidates_hard, search_candidates

logger = logging.getLogger(__name__)

MAX_RESULT_CHARS = 6000


def list_jds() -> list[dict]:
    """Liệt kê các mô tả công việc (JD) đang có, kèm jd_id."""
    return jd_repository.list_all()


def get_jd(jd_id: str) -> dict:
    """Xem yêu cầu và rubric của một JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    return found[1].model_dump(exclude={"schema_version"})


def search_cvs(
    query: Annotated[str, Field(min_length=2, max_length=500, description="Kỹ năng, công nghệ, vai trò")],
    min_years_experience: Annotated[float | None, Field(ge=0, le=50)] = None,
    location: str | None = None,
    limit: Annotated[int, Field(ge=1, le=10)] = 5,
) -> list[dict]:
    """Tìm ứng viên theo nội dung CV (full-text và ngữ nghĩa)."""
    request = SearchRequest(query=query, min_years_experience=min_years_experience, location=location, limit=limit)
    # Bỏ điểm RRF: chỉ có ý nghĩa để sắp xếp, mà danh sách đã xếp sẵn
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
    if not row or row["parse_status"] != "parsed":
        raise NotFoundError("Không tìm thấy hồ sơ đã phân tích")
    parsed = row.pop("parsed_json") or {}
    keys = ("summary", "experiences", "projects", "education", "certifications", "languages")
    return {**row, **{key: parsed.get(key) for key in keys}}


def screen_candidates(
    jd_id: str,
    cv_ids: Annotated[list[UUID] | None, Field(max_length=5, description="Bỏ trống: chấm các CV mới nhất")] = None,
    limit: Annotated[int, Field(ge=1, le=5)] = 5,
) -> dict:
    """Chấm điểm ứng viên theo rubric của JD (tốn chi phí LLM nếu chưa có cache). Tối đa 5 CV mỗi lần."""
    outcome = screen(ScreenRequest(jd_id=jd_id, cv_ids=cv_ids, limit=limit))
    # Chỉ gửi phần cần để so sánh; trích dẫn bằng chứng dài nên để lại cho API /screen
    results = [
        {
            "cv_id": r["cv_id"],
            "total_score": r["total_score"],
            "band": r["band"],
            "hard_filter_passed": r["hard_filter_passed"],
            "criteria": {c["criterion_id"]: c["raw_score"] for c in r["criterion_scores"]},
            "gaps": [gap[:160] for gap in r["gaps"][:4]],
        }
        for r in outcome["results"]
    ]
    return {"results": results, "errors": outcome["errors"]}


def get_ranking(jd_id: str, limit: Annotated[int, Field(ge=1, le=20)] = 10) -> list[dict]:
    """Xem bảng xếp hạng đã chấm của một JD (không tốn chi phí LLM)."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    drop = ("prompt_version", "model_id")
    return [{k: v for k, v in row.items() if k not in drop} for row in score_repository.ranking(found[0], limit)]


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


TOOLS: dict[str, Callable] = {
    fn.__name__: fn
    for fn in (
        list_jds, get_jd, list_applicants, search_cvs, filter_cvs, get_candidate,
        screen_candidates, get_ranking, get_stats,
    )
}


def tool_schemas() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (fn.__doc__ or name).strip(),
                "parameters": TypeAdapter(fn).json_schema(),
            },
        }
        for name, fn in TOOLS.items()
    ]


def execute(name: str, raw_arguments: str) -> tuple[str, bool]:
    """Chạy công cụ. Lỗi được trả về dạng văn bản để LLM tự sửa, không làm sập vòng lặp."""
    fn = TOOLS.get(name)
    if fn is None:
        return f"Error: không có công cụ '{name}'", False
    try:
        arguments = json.loads(raw_arguments or "{}")
        if not isinstance(arguments, dict):
            return "Error: tham số phải là JSON object", False
        # TypeAdapter kiểm tra kiểu/giới hạn rồi mới gọi hàm
        result = TypeAdapter(fn).validate_python(arguments)
    except json.JSONDecodeError:
        return "Error: tham số không phải JSON hợp lệ", False
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return f"Error: tham số không hợp lệ ({problems})", False
    except NotFoundError as exc:
        return f"Error: {exc}", False
    except Exception:  # không đưa chi tiết hạ tầng cho LLM và người dùng
        logger.exception("tool failed name=%s", name)
        return f"Error: công cụ '{name}' thất bại", False

    text = json.dumps(result, ensure_ascii=False, default=str, separators=(",", ":"))
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + " ...[đã cắt bớt, hãy thu hẹp truy vấn]"
    return text, True
