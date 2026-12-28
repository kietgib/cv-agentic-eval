"""Chuẩn hoá và nhận diện địa điểm."""

import re

LOCATION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Ho Chi Minh City", re.compile(r"\b(?:tp\.?\s*hcm|tp\.?\s*hồ\s*chí\s*minh|hồ\s*chí\s*minh|ho\s*chi\s*minh|hcmc|hcm|sài\s*gòn|sai\s*gon)\b", re.IGNORECASE)),
    ("Hanoi", re.compile(r"\b(?:tp\.?\s*hà\s*nội|hà\s*nội|ha\s*noi|hanoi)\b", re.IGNORECASE)),
    ("Da Nang", re.compile(r"\b(?:tp\.?\s*đà\s*nẵng|đà\s*nẵng|da\s*nang|danang)\b", re.IGNORECASE)),
    ("Hue", re.compile(r"\b(?:thừa\s*thiên\s*huế|tp\.?\s*huế|huế|hue)\b", re.IGNORECASE)),
    ("Can Tho", re.compile(r"\b(?:cần\s*thơ|can\s*tho)\b", re.IGNORECASE)),
    ("Hai Phong", re.compile(r"\b(?:hải\s*phòng|hai\s*phong)\b", re.IGNORECASE)),
    ("Binh Duong", re.compile(r"\b(?:bình\s*dương|binh\s*duong)\b", re.IGNORECASE)),
    ("Dong Nai", re.compile(r"\b(?:đồng\s*nai|dong\s*nai|biên\s*hòa|bien\s*hoa)\b", re.IGNORECASE)),
    ("Remote", re.compile(r"\bremote\b", re.IGNORECASE)),
]


def normalize_location(raw: str | None) -> str | None:
    if not raw:
        return None
    for canonical, pattern in LOCATION_PATTERNS:
        if pattern.search(raw):
            return canonical
    return raw.strip() or None


def detect_location(header_text: str) -> str | None:
    address_lines = re.findall(
        r"(?i)(?:địa\s*chỉ|địa\s*điểm|chỗ\s*ở|address|location)\s*[:\-–]?\s*([^\n]+)",
        header_text,
    )
    for snippet in [*address_lines, header_text]:
        for canonical, pattern in LOCATION_PATTERNS:
            if pattern.search(snippet):
                return canonical
    return None
