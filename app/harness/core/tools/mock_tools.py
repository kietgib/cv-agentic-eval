from typing import Any

from pydantic import BaseModel, Field

from app.harness.core.tools.base import BaseTool

SYNTHETIC_CANDIDATES: dict[str, dict[str, Any]] = {
    "C001": {
        "candidate_id": "C001",
        "full_name": "Nguyen Van A (Synthetic)",
        "role": "Backend Python Engineer",
        "years_experience": 4,
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "location": "Ho Chi Minh City",
    },
    "C002": {
        "candidate_id": "C002",
        "full_name": "Tran Thi B (Synthetic)",
        "role": "MLOps Engineer",
        "years_experience": 3,
        "skills": ["Python", "Kubernetes", "PyTorch", "CI/CD"],
        "location": "Hanoi",
    },
    "C003": {
        "candidate_id": "C003",
        "full_name": "Le Van C (Synthetic)",
        "role": "Senior Backend Engineer",
        "years_experience": 6,
        "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "AWS"],
        "location": "Ho Chi Minh City",
    },
    "C004": {
        "candidate_id": "C004",
        "full_name": "Pham Thi D (Synthetic)",
        "role": "Data Engineer",
        "years_experience": 2,
        "skills": ["Python", "SQL", "Spark", "Airflow"],
        "location": "Da Nang",
    },
}

SYNTHETIC_JDS: dict[str, dict[str, Any]] = {
    "JD001": {
        "jd_id": "JD001",
        "title": "Senior Backend Python Engineer",
        "min_years": 3,
        "location": "Ho Chi Minh City",
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "nice_to_have_skills": ["Docker", "Redis", "AWS"],
    },
    "JD002": {
        "jd_id": "JD002",
        "title": "MLOps Platform Engineer",
        "min_years": 2,
        "location": "Hanoi",
        "required_skills": ["Python", "Kubernetes", "CI/CD"],
        "nice_to_have_skills": ["PyTorch", "Docker"],
    },
}


class GetCandidateProfileArgs(BaseModel):
    """Arguments for get_candidate_profile tool."""

    candidate_id: str = Field(..., min_length=1, description="Synthetic candidate ID, e.g. C001")


class GetCandidateProfileTool(BaseTool):
    """Mock tool returning synthetic candidate profile data by ID."""

    name = "get_candidate_profile"
    description = "Retrieve a synthetic candidate profile by candidate_id."
    args_schema = GetCandidateProfileArgs

    async def execute(self, arguments: GetCandidateProfileArgs) -> dict[str, Any]:
        profile = SYNTHETIC_CANDIDATES.get(arguments.candidate_id)
        if profile is None:
            return {
                "found": False,
                "candidate_id": arguments.candidate_id,
                "message": "Candidate not found",
            }
        return {"found": True, **profile}


class SearchCandidatesArgs(BaseModel):
    """Arguments for search_candidates tool."""

    skill: str | None = Field(default=None, description="Skill keyword to filter by")
    min_years: int | None = Field(default=None, ge=0, description="Minimum years of experience")
    location: str | None = Field(default=None, description="City or location keyword")


class SearchCandidatesTool(BaseTool):
    """Mock tool to search synthetic candidates by skill, experience, and location."""

    name = "search_candidates"
    description = "Search synthetic candidates using optional skill, min_years, and location."
    args_schema = SearchCandidatesArgs

    async def execute(self, arguments: SearchCandidatesArgs) -> dict[str, Any]:
        matches: list[dict[str, Any]] = []
        skill_kw = arguments.skill.strip().lower() if arguments.skill else None
        location_kw = arguments.location.strip().lower() if arguments.location else None

        for candidate in SYNTHETIC_CANDIDATES.values():
            if (
                arguments.min_years is not None
                and candidate["years_experience"] < arguments.min_years
            ):
                continue
            if location_kw and location_kw not in candidate["location"].lower():
                continue
            if skill_kw and not any(skill_kw in s.lower() for s in candidate["skills"]):
                continue
            matches.append(candidate)

        return {"total": len(matches), "candidates": matches}


class GetJobDescriptionArgs(BaseModel):
    """Arguments for get_job_description tool."""

    jd_id: str = Field(..., min_length=1, description="Synthetic job description ID, e.g. JD001")


class GetJobDescriptionTool(BaseTool):
    """Mock tool returning a synthetic job description by ID."""

    name = "get_job_description"
    description = "Retrieve a synthetic job description by jd_id."
    args_schema = GetJobDescriptionArgs

    async def execute(self, arguments: GetJobDescriptionArgs) -> dict[str, Any]:
        jd = SYNTHETIC_JDS.get(arguments.jd_id)
        if jd is None:
            return {
                "found": False,
                "jd_id": arguments.jd_id,
                "message": "Job description not found",
            }
        return {"found": True, **jd}


class CompareCandidatesArgs(BaseModel):
    """Arguments for compare_candidates tool."""

    candidate_ids: list[str] = Field(
        ...,
        min_length=2,
        max_length=5,
        description="List of 2 to 5 synthetic candidate IDs to compare",
    )
    jd_id: str | None = Field(
        default=None,
        description="Optional job description ID to evaluate skill overlap against",
    )


class CompareCandidatesTool(BaseTool):
    """Mock tool comparing multiple synthetic candidates side by side."""

    name = "compare_candidates"
    description = (
        "Compare 2 to 5 synthetic candidates on experience, skills, and optional JD match."
    )
    args_schema = CompareCandidatesArgs

    async def execute(self, arguments: CompareCandidatesArgs) -> dict[str, Any]:
        jd = SYNTHETIC_JDS.get(arguments.jd_id) if arguments.jd_id else None
        required_skills = {s.lower(): s for s in jd["required_skills"]} if jd else {}

        comparisons: list[dict[str, Any]] = []
        missing_ids: list[str] = []

        for cid in arguments.candidate_ids:
            candidate = SYNTHETIC_CANDIDATES.get(cid)
            if candidate is None:
                missing_ids.append(cid)
                continue

            entry: dict[str, Any] = {
                "candidate_id": candidate["candidate_id"],
                "full_name": candidate["full_name"],
                "role": candidate["role"],
                "years_experience": candidate["years_experience"],
                "location": candidate["location"],
                "skills": candidate["skills"],
            }

            if jd is not None:
                cand_skills_lower = {s.lower() for s in candidate["skills"]}
                matched = [
                    orig for key, orig in required_skills.items() if key in cand_skills_lower
                ]
                missing = [
                    orig for key, orig in required_skills.items() if key not in cand_skills_lower
                ]
                entry["matched_required_skills"] = matched
                entry["missing_required_skills"] = missing
                entry["meets_min_years"] = candidate["years_experience"] >= jd["min_years"]

            comparisons.append(entry)

        return {
            "jd_id": arguments.jd_id,
            "jd_found": jd is not None if arguments.jd_id else None,
            "comparisons": comparisons,
            "missing_candidate_ids": missing_ids,
        }
