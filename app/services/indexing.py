"""Dựng dữ liệu phục vụ tìm kiếm từ hồ sơ đã che PII."""

from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.infrastructure.embedding_client import embed_text
from app.processing.text import fold, normalize_skills


@dataclass(frozen=True)
class SearchIndex:
    skills: list[str]
    education_level: str | None
    search_text: str
    embedding: list[float] | None
    embedding_model: str | None


def build_index(payload: dict[str, Any], masked_text: str) -> SearchIndex:
    skills = normalize_skills(payload.get("skills", []))
    highlights = [
        line
        for item in [*payload.get("experiences", []), *payload.get("projects", [])]
        for line in [*item.get("tech_stack", []), *item.get("highlights", [])]
    ]
    profile = " ".join([payload.get("summary", ""), ", ".join(skills), *highlights])
    education = payload.get("education") or []
    embedding = embed_text(profile)
    return SearchIndex(
        skills=skills,
        education_level=(education[0].get("degree") or None) if education else None,
        search_text=fold(f"{profile} {masked_text}"),
        embedding=embedding,
        embedding_model=settings.embedding_model if embedding else None,
    )
