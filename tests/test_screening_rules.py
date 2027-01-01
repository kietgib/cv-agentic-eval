import json
from pathlib import Path

from app.processing.hard_filter import evaluate_hard_filter
from app.processing.pii_masker import mask_pii
from app.processing.scorer import band_for, is_grounded
from contracts.schemas import JobDescription

JD = JobDescription.model_validate(json.loads(Path("tests/fixtures/golden_jd.json").read_text(encoding="utf-8")))


def test_hard_filter_accepts_skill_aliases_and_remote():
    assert evaluate_hard_filter(JD, 2.0, "Remote", ["Python", "Postgres", "RESTful API"]) == []


def test_hard_filter_reports_every_reason():
    reasons = evaluate_hard_filter(JD, 0.5, "Da Nang", ["PHP"])
    assert len(reasons) == 3


def test_evidence_must_exist_in_cv():
    cv = "Xây dựng REST API\nbằng FastAPI"
    assert is_grounded("rest api bằng fastapi", cv)
    assert not is_grounded("10 năm kinh nghiệm Kubernetes", cv)
    assert not is_grounded("", cv)


def test_bands():
    assert [band_for(x) for x in (75, 50, 49.9)] == ["shortlist", "borderline", "below_threshold"]


def test_unlabelled_header_name_and_profile_url_are_masked():
    result = mask_pii("Nguyễn Văn An\nBackend Developer\ngithub.com/nvan\nPython")
    assert "An\n" not in result.masked_text
    assert "github.com" not in result.masked_text
    assert "Backend Developer" in result.masked_text
