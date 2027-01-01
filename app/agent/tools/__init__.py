"""Công cụ của trợ lý. Dùng chung cho agent loop và MCP server."""

from app.agent.tools.cv_tools import (
    filter_cvs,
    get_candidate,
    get_candidate_applications,
    list_cvs,
    search_cv_evidence,
    search_cvs,
)
from app.agent.tools.jd_tools import get_jd, get_stats, list_applicants, list_jds
from app.agent.tools.registry import MAX_RESULT_CHARS, TOOLS, execute, tool_schemas
from app.agent.tools.screening_tools import (
    compare_candidates,
    get_ranking,
    get_score_detail,
    screen_candidates,
)
from app.repositories import application_repository, cv_repository, jd_repository, score_repository
from app.services.screening import screen

__all__ = [
    "MAX_RESULT_CHARS",
    "TOOLS",
    "application_repository",
    "compare_candidates",
    "cv_repository",
    "execute",
    "filter_cvs",
    "get_candidate",
    "get_candidate_applications",
    "get_jd",
    "get_ranking",
    "get_score_detail",
    "get_stats",
    "jd_repository",
    "list_applicants",
    "list_cvs",
    "list_jds",
    "score_repository",
    "screen",
    "screen_candidates",
    "search_cv_evidence",
    "search_cvs",
    "tool_schemas",
]
