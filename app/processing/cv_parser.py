"""Văn bản đã che PII -> ParsedCV qua LLM."""

import re

from pydantic import ValidationError

from app.core.errors import UpstreamError
from app.infrastructure.llm_client import call_chat_completions
from app.processing.prompts import SYSTEM_PROMPT
from app.schemas.parsed_cv import LLMParsePayload, ParsedCV


def _strip_code_fence(raw: str) -> str:
    text = raw.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else text


def parse_cv_allowlist(masked_text: str) -> tuple[ParsedCV, list[str]]:
    """Trả về (ParsedCV sạch PII, danh sách tên PII phát hiện thêm chỉ để tẩy nốt masked_text)."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Trích xuất JSON năng lực từ nội dung CV sau:\n\n{masked_text}"},
    ]

    for attempt in range(2):
        raw_content = call_chat_completions(messages)
        cleaned_json = _strip_code_fence(raw_content)
        try:
            parsed = LLMParsePayload.model_validate_json(cleaned_json)
            detected_names = [
                n.strip()
                for n in parsed.detected_pii_names
                if n and n.strip() and "[CANDIDATE_NAME]" not in n
            ]
            clean_cv = ParsedCV(**parsed.model_dump(exclude={"detected_pii_names"}))
            return clean_cv, detected_names
        except ValidationError as exc:
            if attempt == 1:
                raise UpstreamError(f"LLM JSON schema validation failed: {len(exc.errors())} errors") from exc
            messages.append({"role": "assistant", "content": cleaned_json})
            messages.append({
                "role": "user",
                "content": "JSON vừa rồi chưa khớp schema bắt buộc. Hãy sửa lại và chỉ trả về JSON hợp lệ.",
            })

    raise UpstreamError("Không thể parse CV thành JSON hợp lệ")
