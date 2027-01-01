from app.repositories import cv_repository
from app.schemas.cv import HardFilterRequest
from app.services.search import filter_candidates_hard


def test_search_normalizes_location_and_skills(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        cv_repository,
        "filter_parsed",
        lambda criteria, location, skills: seen.update(location=location, skills=skills) or [],
    )

    filter_candidates_hard(HardFilterRequest(location="hcm", required_skills=[" Python ", ""]))

    assert seen == {"location": "Ho Chi Minh City", "skills": ["python"]}
