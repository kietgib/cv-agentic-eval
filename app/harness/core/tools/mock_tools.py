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
}


class GetCandidateProfileArgs(BaseModel):
    """Arguments for get_candidate_profile tool."""

    candidate_id: str = Field(..., min_length=1, description="Synthetic candidate ID, e.g. C001")


class GetCandidateProfileTool(BaseTool):
    """Mock tool returning synthetic candidate profile data for runtime testing."""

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
