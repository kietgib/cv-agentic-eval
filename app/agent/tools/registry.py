"""Tổng hợp TOOLS, sinh JSON schema và thực thi công cụ an toàn cho agent loop & MCP."""

import json
import logging
from collections.abc import Callable

from pydantic import TypeAdapter, ValidationError

from app.agent.tools.cv_tools import (
    filter_cvs,
    get_candidate,
    get_candidate_applications,
    list_cvs,
    search_cv_evidence,
    search_cvs,
)
from app.agent.tools.jd_tools import get_jd, get_stats, list_applicants, list_jds
from app.agent.tools.screening_tools import (
    compare_candidates,
    get_ranking,
    get_score_detail,
    screen_candidates,
)
from app.core.errors import NotFoundError

logger = logging.getLogger(__name__)

MAX_RESULT_CHARS = 6000

TOOLS: dict[str, Callable] = {
    fn.__name__: fn
    for fn in (
        list_jds,
        get_jd,
        list_applicants,
        list_cvs,
        search_cvs,
        filter_cvs,
        get_candidate,
        screen_candidates,
        get_ranking,
        get_stats,
        get_score_detail,
        compare_candidates,
        get_candidate_applications,
        search_cv_evidence,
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
        result = TypeAdapter(fn).validate_python(arguments)
    except json.JSONDecodeError:
        return "Error: tham số không phải JSON hợp lệ", False
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return f"Error: tham số không hợp lệ ({problems})", False
    except NotFoundError as exc:
        return f"Error: {exc}", False
    except Exception:
        logger.exception("tool failed name=%s", name)
        return f"Error: công cụ '{name}' thất bại", False

    text = json.dumps(result, ensure_ascii=False, default=str, separators=(",", ":"))
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + " ...[đã cắt bớt, hãy thu hẹp truy vấn]"
    return text, True
