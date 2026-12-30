"""Chấm điểm theo rubric bằng LLM, rồi tự kiểm chứng bằng chứng và tự tính tổng trong code."""

import json
import re

from pydantic import BaseModel, Field, ValidationError

from app.core.errors import UpstreamError
from app.infrastructure.llm_client import call_chat_completions
from app.processing.prompts import SCORING_PROMPT
from app.processing.text import fold
from contracts.schemas import CriterionScore, JobDescription

SHORTLIST_MIN = 75.0
BORDERLINE_MIN = 50.0
MIN_EVIDENCE_CHARS = 4


class _LLMCriterion(BaseModel):
    criterion_id: str
    raw_score: float = Field(..., ge=0, le=10)
    evidence_snippet: str = ""


class _LLMScore(BaseModel):
    criteria: list[_LLMCriterion]
    gaps: list[str] = Field(default_factory=list)


def is_grounded(evidence: str, masked_text: str) -> bool:
    needle = fold(evidence).strip(" .\"'-")
    return len(needle) >= MIN_EVIDENCE_CHARS and needle in fold(masked_text)


def band_for(total: float) -> str:
    if total >= SHORTLIST_MIN:
        return "shortlist"
    return "borderline" if total >= BORDERLINE_MIN else "below_threshold"


def _ask_llm(jd: JobDescription, masked_text: str, hr_note: str | None = None) -> _LLMScore:
    rubric = [c.model_dump(exclude={"weight"}) for c in jd.rubric]
    hr_guidance = (
        f"\nLưu ý rà soát thêm từ HR (chỉ chấm cao hơn nếu có bằng chứng nguyên văn trong CV): {hr_note.strip()}"
        if hr_note and hr_note.strip()
        else ""
    )
    user = (
        f"Vị trí: {jd.title}\nRubric: {json.dumps(rubric, ensure_ascii=False)}{hr_guidance}\n"
        f"<cv>\n{masked_text.replace('</cv>', '')}\n</cv>"
    )
    messages = [{"role": "system", "content": SCORING_PROMPT}, {"role": "user", "content": user}]
    for attempt in range(2):
        raw = call_chat_completions(messages).strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        try:
            return _LLMScore.model_validate_json(raw)
        except ValidationError as exc:
            if attempt:
                raise UpstreamError(f"LLM scoring JSON không hợp lệ: {len(exc.errors())} lỗi") from exc
            messages += [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": "JSON chưa đúng cấu trúc. Chỉ trả về JSON hợp lệ."},
            ]
    raise UpstreamError("LLM scoring thất bại")


def score_cv(
    jd: JobDescription,
    masked_text: str,
    hr_note: str | None = None,
) -> tuple[list[CriterionScore], list[str], float]:
    result = _ask_llm(jd, masked_text, hr_note=hr_note)
    by_id = {c.criterion_id: c for c in result.criteria}
    scores: list[CriterionScore] = []
    gaps = [g.strip() for g in result.gaps if g.strip()]

    for criterion in jd.rubric:
        answer = by_id.get(criterion.criterion_id)
        raw = answer.raw_score if answer else 0.0
        evidence = answer.evidence_snippet.strip() if answer else ""
        grounded = is_grounded(evidence, masked_text)
        if raw > 0 and not grounded:
            gaps.append(f"Không xác minh được bằng chứng cho tiêu chí: {criterion.name}")
            raw = 0.0
        scores.append(
            CriterionScore(
                criterion_id=criterion.criterion_id,
                raw_score=raw,
                weighted_score=round(raw * criterion.weight / 10, 2),
                evidence_snippet=evidence,
                grounding_verified=grounded,
            )
        )

    total = round(min(100.0, sum(s.weighted_score for s in scores)), 2)
    return scores, gaps, total
