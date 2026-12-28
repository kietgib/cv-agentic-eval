"""Schema allow-list cho dữ liệu trích xuất từ CV."""

from typing import Any

from pydantic import BaseModel, Field, field_validator


def _none_to_list(value: Any) -> Any:
    return [] if value is None else value


class ParsedExperience(BaseModel):
    role: str = ""
    duration_months: int = Field(default=0, ge=0, le=600)
    tech_stack: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)

    _fix_lists = field_validator("tech_stack", "highlights", mode="before")(_none_to_list)

    @field_validator("duration_months", mode="before")
    @classmethod
    def _none_to_zero(cls, value: Any) -> Any:
        return 0 if value is None else value


class ParsedEducation(BaseModel):
    degree: str = ""
    major: str = ""


class ParsedProject(BaseModel):
    name: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)

    _fix_lists = field_validator("tech_stack", "highlights", mode="before")(_none_to_list)


class ParsedCV(BaseModel):
    location: str | None = None
    years_experience: float = Field(default=0.0, ge=0.0, le=50.0)
    skills: list[str] = Field(default_factory=list)
    summary: str = ""
    experiences: list[ParsedExperience] = Field(default_factory=list)
    education: list[ParsedEducation] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[ParsedProject] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    _fix_lists = field_validator(
        "skills", "experiences", "education", "certifications", "projects", "languages",
        mode="before",
    )(_none_to_list)

    @field_validator("years_experience", mode="before")
    @classmethod
    def _clamp_years(cls, value: Any) -> float:
        if value is None:
            return 0.0
        return round(max(0.0, min(50.0, float(value))), 1)

    @field_validator("skills", mode="after")
    @classmethod
    def _dedupe_skills(cls, values: list[str]) -> list[str]:
        seen: set[str] = set()
        deduped: list[str] = []
        for item in values:
            clean = item.strip()
            key = clean.lower()
            if clean and key not in seen:
                seen.add(key)
                deduped.append(clean)
        return deduped


class LLMParsePayload(ParsedCV):
    detected_pii_names: list[str] = Field(default_factory=list)

    _fix_pii_list = field_validator("detected_pii_names", mode="before")(_none_to_list)
