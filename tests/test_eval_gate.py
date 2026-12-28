from scoring import evaluate_case, summarize

CASE = {"cv_id": "golden_x", "expected_hard_filter_pass": True, "expected_score_min": 70,
        "expected_score_max": 90, "expected_band": "shortlist", "must_cite_terms": ["FastAPI"]}
RESULT = {"hard_filter_passed": True, "total_score": 80, "band": "shortlist",
          "criterion_scores": [{"evidence_snippet": "dùng FastAPI"}]}


def test_case_passes_and_pii_leak_fails():
    assert evaluate_case(CASE, {"pii_clean": True}, RESULT)["passed"]
    assert not evaluate_case(CASE, {"pii_clean": False}, RESULT)["passed"]


def test_gate_requires_at_least_baseline():
    ok = evaluate_case(CASE, {"pii_clean": True}, RESULT)
    bad = {**ok, "passed": False}
    assert summarize([ok, ok, ok, bad], 0.75, 0.7)["gate_passed"]
    assert not summarize([ok, ok, ok, bad], 0.9, 0.7)["gate_passed"]
    assert not summarize([], None, 0.0)["gate_passed"]
