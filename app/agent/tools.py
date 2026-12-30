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


def get_score_detail(jd_id: str, cv_id: UUID) -> dict:
    """Xem chi tiết điểm từng tiêu chí, bằng chứng trích dẫn và điểm thiếu sót của một CV với JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    score = score_repository.find_latest(found[0], cv_id)
    if not score:
        raise NotFoundError("CV này chưa được chấm cho JD đã chọn")
    return {
        "jd_id": jd_id,
        "cv_id": str(cv_id),
        "total_score": score["total_score"],
        "band": score["band"],
        "hard_filter_passed": score["hard_filter_passed"],
        "criterion_scores": score["criterion_scores_json"],
        "gaps": score["gaps_json"],
        "scored_at": score["created_at"],
    }


def compare_candidates(
    jd_id: str,
    cv_ids: Annotated[list[UUID], Field(min_length=2, max_length=5, description="Danh sách 2 đến 5 cv_id cần so sánh")],
) -> dict:
    """So sánh trực tiếp 2 đến 5 ứng viên theo hồ sơ ẩn danh và điểm chấm của một JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    jd_uuid, jd = found

    comparisons: list[dict] = []
    missing_cv_ids: list[str] = []
    for cid in cv_ids:
        profile = cv_repository.get_profile(cid)
        if not profile or profile["parse_status"] != "parsed":
            missing_cv_ids.append(str(cid))
            continue
        score = score_repository.find_latest(jd_uuid, cid)
        entry = {
            "cv_id": str(cid),
            "years_experience": profile["years_experience"],
            "location": profile["location"],
            "skills": profile["skills"],
            "scored": score is not None,
        }
        if score:
            entry.update(
                {
                    "total_score": score["total_score"],
                    "band": score["band"],
                    "hard_filter_passed": score["hard_filter_passed"],
                    "criteria": {
                        c["criterion_id"]: c["raw_score"] for c in (score["criterion_scores_json"] or [])
                    },
                    "gaps": [g[:140] for g in (score["gaps_json"] or [])[:3]],
                }
            )
        comparisons.append(entry)

    comparisons.sort(key=lambda item: item.get("total_score", -1), reverse=True)
    return {
        "jd_id": jd.jd_id,
        "jd_title": jd.title,
        "min_years_exp": jd.min_years_exp,
        "must_have_skills": jd.must_have_skills,
        "comparisons": comparisons,
        "missing_cv_ids": missing_cv_ids,
    }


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


TOOLS: dict[str, Callable] = {
    fn.__name__: fn
    for fn in (
        list_jds, get_jd, list_applicants, list_cvs, search_cvs, filter_cvs, get_candidate,
        screen_candidates, get_ranking, get_stats,
        get_score_detail, compare_candidates, get_candidate_applications, search_cv_evidence,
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
