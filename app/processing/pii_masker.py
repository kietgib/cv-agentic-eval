"""Che và kiểm tra rò rỉ thông tin định danh (PII)."""

import re
import unicodedata
from dataclasses import dataclass, field

from app.processing.location import detect_location
from app.processing.text import fold

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(r"(?<![\w+])(?:\+?84|0)(?:[\s.\-]*\d){8,10}(?!\d)")
ID_NUMBER_PATTERN = re.compile(
    r"(?i)((?:cccd|cmnd|hộ\s*chiếu|passport|citizen\s*id|id\s*no\.?)\s*[:\-–]?\s*)(?!\[ID_NUMBER\])[\w\-]{6,15}"
)

# Chỉ khớp ở đầu dòng hoặc sau '|' / ';' để tránh che nhầm "Project name:" / "Company name:"
NAME_LABEL_PATTERN = re.compile(
    r"(?im)((?:^|[|;])[^\S\n]*(?:họ\s*và\s*tên|họ\s*tên|ứng\s*viên|full\s*name|"
    r"candidate(?:\s+name)?|applicant(?:\s+name)?|name)[^\S\n]*[:\-–][^\S\n]*)"
    r"([^\n|;]+?(?=\s*(?:[|;\n]|$)))"
)

PROFILE_URL_PATTERN = re.compile(
    r"(?i)(?:https?://)?(?:www\.)?(?:linkedin\.com/in|github\.com|facebook\.com|fb\.com)/[\w.\-%/]+"
)

# Họ phổ biến (đã bỏ dấu) để nhận ra tên đứng một mình ở đầu CV, không có nhãn "Họ tên:"
COMMON_SURNAMES = frozenset(
    "nguyen tran le pham hoang huynh phan vu vo dang bui do ho ngo duong ly dinh doan "
    "trinh mai truong lam dao cao luong luu chu ta ton thai quach".split()
)
HEADER_NAME_LINES = 3


def _find_header_name(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("=== PAGE")]
    for line in lines[:HEADER_NAME_LINES]:
        words = line.split()
        if not 2 <= len(words) <= 5 or not all(w.isalpha() and w[0].isupper() for w in words):
            continue
        folded = [fold(w) for w in words]
        if folded[0] in COMMON_SURNAMES or folded[-1] in COMMON_SURNAMES:
            return line
    return None


REGEX_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("profile_url", PROFILE_URL_PATTERN, "[PROFILE_URL]"),
    ("email", EMAIL_PATTERN, "[EMAIL]"),
    ("phone", PHONE_PATTERN, "[PHONE]"),
    ("id_number", ID_NUMBER_PATTERN, r"\1[ID_NUMBER]"),
    ("dob", re.compile(r"(?i)((?:ngày\s*sinh|năm\s*sinh|dob|date\s*of\s*birth)\s*[:\-–]?\s*|\bborn\s*[:\-–]\s*)[^\n|;]+?(?=\s*(?:[|;\n]|$))"), r"\1[DOB]"),
    ("gender", re.compile(r"(?i)((?:giới\s*tính|gender|sex)\s*[:\-–]?\s*)(?:nam|nữ|khác|male|female|non-binary|other)\b"), r"\1[GENDER]"),
    ("marital_status", re.compile(r"(?i)((?:tình\s*trạng\s*hôn\s*nhân|hôn\s*nhân|marital\s*status)\s*[:\-–]?\s*)[^\n|;]+?(?=\s*(?:[|;\n]|$))"), r"\1[MARITAL_STATUS]"),
    ("origin_demo", re.compile(r"(?i)((?:quê\s*quán|nơi\s*sinh|quốc\s*tịch|dân\s*tộc|tôn\s*giáo|hometown|place\s*of\s*birth|nationality|ethnicity|religion)\s*[:\-–]?\s*)[^\n|;]+?(?=\s*(?:[|;\n]|$))"), r"\1[REDACTED_DEMO]"),
    ("address", re.compile(r"(?i)((?:địa\s*chỉ|chỗ\s*ở\s*hiện\s*tại|thường\s*trú|tạm\s*trú)\s*[:\-–]?\s*|(?:\bđịa\s*điểm|\bcurrent\s*address|\baddress|\blocation)\s*[:\-–]\s*)[^\n|;]+?(?=\s*(?:[|;\n]|$))"), r"\1[ADDRESS]"),
]


@dataclass
class MaskResult:
    masked_text: str
    inferred_location: str | None
    detected_names: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)


def _compile_entity_pattern(entity: str) -> re.Pattern[str]:
    # Ghép theo \s+ để vẫn bắt được tên bị ngắt dòng trong PDF
    parts = [re.escape(p) for p in entity.strip().split()]
    return re.compile(rf"(?<!\w){r'\s+'.join(parts)}(?!\w)", re.IGNORECASE)


def redact_known_entities(text: str, entities: list[str], placeholder: str = "[CANDIDATE_NAME]") -> str:
    cleaned = sorted(
        {e.strip() for e in entities if e and len(e.strip()) >= 2},
        key=len,
        reverse=True,
    )
    result = text
    for entity in cleaned:
        result = _compile_entity_pattern(entity).sub(placeholder, result)
    return result


def mask_pii(text: str) -> MaskResult:
    normalized = unicodedata.normalize("NFC", text)
    header_window = "\n".join(normalized.splitlines()[:25])
    inferred_location = detect_location(header_window)

    stats: dict[str, int] = {}
    detected_names: list[str] = []
    result = normalized

    def _replace_name_label(match: re.Match[str]) -> str:
        raw_name = match.group(2).strip()
        if raw_name and 2 <= len(raw_name.split()) <= 6 and not any(ch in raw_name for ch in "[]():,"):
            detected_names.append(raw_name)
        return f"{match.group(1)}[CANDIDATE_NAME]"

    result, label_count = NAME_LABEL_PATTERN.subn(_replace_name_label, result)
    if label_count:
        stats["candidate_name_label"] = label_count

    header_name = _find_header_name(result)
    if header_name:
        detected_names.append(header_name)
        stats["candidate_name_header"] = 1

    if detected_names:
        result = redact_known_entities(result, detected_names)

    for rule_name, pattern, replacement in REGEX_RULES:
        result, count = pattern.subn(replacement, result)
        if count:
            stats[rule_name] = count

    return MaskResult(
        masked_text=result,
        inferred_location=inferred_location,
        detected_names=list(dict.fromkeys(detected_names)),
        stats=stats,
    )


def find_pii_leaks(text: str, known_names: list[str] | None = None) -> dict[str, int]:
    """Quét lại văn bản/JSON đã làm sạch; chỉ trả số lượng theo loại để an toàn khi log."""
    leaks: dict[str, int] = {}
    for label, pattern in (
        ("email", EMAIL_PATTERN),
        ("phone", PHONE_PATTERN),
        ("id_number", ID_NUMBER_PATTERN),
    ):
        hits = len(pattern.findall(text))
        if hits:
            leaks[label] = hits

    if known_names:
        name_hits = 0
        for name in {n.strip() for n in known_names if n and len(n.strip()) >= 2}:
            name_hits += len(_compile_entity_pattern(name).findall(text))
        if name_hits:
            leaks["candidate_name"] = name_hits

    return leaks
