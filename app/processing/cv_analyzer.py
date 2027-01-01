"""Pipeline thuần (không DB/R2): văn bản đã che -> hồ sơ năng lực sạch PII."""

import json
from dataclasses import dataclass
from typing import Any

from app.processing.cv_parser import parse_cv_allowlist
from app.processing.location import normalize_location
from app.processing.pii_masker import MaskResult, find_pii_leaks, redact_known_entities


@dataclass(frozen=True)
class CVAnalysis:
    masked_text: str
    payload: dict[str, Any]
    location: str | None
    years_experience: float
    text_leaks: dict[str, int]
    json_leaks: dict[str, int]

    @property
    def pii_clean(self) -> bool:
        return not self.text_leaks and not self.json_leaks


def _scrub_obj(value: Any, names: list[str]) -> Any:
    if isinstance(value, str):
        return redact_known_entities(value, names)
    if isinstance(value, list):
        return [_scrub_obj(v, names) for v in value]
    if isinstance(value, dict):
        return {k: _scrub_obj(v, names) for k, v in value.items()}
    return value


def analyze_cv(mask_result: MaskResult) -> CVAnalysis:
    clean_cv, llm_detected_names = parse_cv_allowlist(mask_result.masked_text)

    all_names = list(dict.fromkeys([*mask_result.detected_names, *llm_detected_names]))
    final_masked_text = redact_known_entities(mask_result.masked_text, all_names)

    final_location = (
        mask_result.inferred_location
        or normalize_location(clean_cv.location)
    )
    clean_payload = _scrub_obj(clean_cv.model_dump(), all_names)
    clean_payload["location"] = final_location

    # Kiểm tra rò rỉ PII (chỉ ghi nhận loại/số lượng, tuyệt đối không log text thô)
    return CVAnalysis(
        masked_text=final_masked_text,
        payload=clean_payload,
        location=final_location,
        years_experience=clean_cv.years_experience,
        text_leaks=find_pii_leaks(final_masked_text, all_names),
        json_leaks=find_pii_leaks(json.dumps(clean_payload, ensure_ascii=False), all_names),
    )
