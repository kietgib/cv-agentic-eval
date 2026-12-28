"""Chuẩn hoá văn bản và tên kỹ năng để so khớp."""

import re
import unicodedata

SKILL_ALIASES = {
    "rest": "rest api",
    "rest apis": "rest api",
    "restful": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "postgres": "postgresql",
    "postgre sql": "postgresql",
    "python3": "python",
    "reactjs": "react",
    "node.js": "nodejs",
}


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng."""
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped).strip()


def normalize_skill(skill: str) -> str:
    key = re.sub(r"\s+", " ", skill.strip().lower())
    return SKILL_ALIASES.get(key, key)


def normalize_skills(skills: list[str]) -> list[str]:
    return list(dict.fromkeys(normalize_skill(s) for s in skills if s.strip()))
