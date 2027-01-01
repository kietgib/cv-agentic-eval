"""Tìm ứng viên: lọc cứng và hybrid search."""

import re

from app.infrastructure.embedding_client import embed_text
from app.processing.location import normalize_location
from app.processing.text import fold, normalize_skills
from app.repositories import cv_repository
from app.schemas.cv import HardFilterRequest, SearchRequest

_QUERY_CACHE_SIZE = 128
_query_cache: dict[str, list[float]] = {}


def _embed_query(query: str) -> list[float] | None:
    """Câu hỏi lặp lại không gọi API embedding nữa. Lần gọi lỗi thì không cache."""
    key = " ".join(query.lower().split())
    if key not in _query_cache:
        vector = embed_text(query, task="retrieval.query")
        if vector is None:
            return None
        if len(_query_cache) >= _QUERY_CACHE_SIZE:
            _query_cache.pop(next(iter(_query_cache)), None)
        _query_cache[key] = vector
    return _query_cache[key]


def filter_candidates_hard(criteria: HardFilterRequest) -> list[dict]:
    location = normalize_location(criteria.location)
    skills = normalize_skills(criteria.required_skills)  # "Postgres" khớp "PostgreSQL"
    return cv_repository.filter_parsed(criteria, location, skills)


def search_candidates(request: SearchRequest) -> list[dict]:
    terms = dict.fromkeys(t for t in re.findall(r"[a-z0-9]+", fold(request.query)) if len(t) > 1)
    return cv_repository.hybrid_search(
        " | ".join(terms),
        _embed_query(request.query),
        request.min_years_experience,
        normalize_location(request.location),
        request.limit,
    )
