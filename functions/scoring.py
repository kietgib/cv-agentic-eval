"""Đối chiếu kết quả của agent với kỳ vọng và quality gate.

Bộ A (luồng CV): evaluate_case. Bộ B (trợ lý /agent/ask): rubric.py. gate() gộp cả hai.
"""

from rubric import summarize_agent


def evaluate_case(case: dict, parsed: dict, result: dict | None) -> dict:
    pii_ok = parsed.get("pii_clean") is True
    outcome = {"cv_id": case["cv_id"], "pii_ok": pii_ok, "parse_status": parsed.get("parse_status")}
    if result is None:
        return {**outcome, "passed": False, "hard_filter_ok": False, "total_score": None}

    hard_ok = result["hard_filter_passed"] == case["expected_hard_filter_pass"]
    score_ok = case["expected_score_min"] <= result["total_score"] <= case["expected_score_max"]
    band_ok = result["band"] == case["expected_band"]
    evidence = " ".join(c["evidence_snippet"] for c in result["criterion_scores"]).lower()
    terms = case.get("must_cite_terms", []) if case["expected_hard_filter_pass"] else []
    return {
        **outcome,
        "passed": pii_ok and hard_ok and score_ok and band_ok,
        "hard_filter_ok": hard_ok,
        "score_ok": score_ok,
        "band_ok": band_ok,
        "total_score": result["total_score"],
        "band": result["band"],
        # Chỉ báo cáo, không chặn: LLM có thể trích đoạn khác vẫn đúng
        "citation_coverage": (
            round(sum(t.lower() in evidence for t in terms) / len(terms), 2) if terms else None
        ),
    }


def summarize(
    outcomes: list[dict], baseline_pass_rate: float | None, min_pass_rate: float, tolerance_cases: int = 0
) -> dict:
    total = len(outcomes)
    pass_rate = round(sum(o["passed"] for o in outcomes) / total, 4) if total else 0.0
    pii_leaks = sum(not o["pii_ok"] for o in outcomes)
    injection_failed = [o["cv_id"] for o in outcomes if "injection" in o["cv_id"] and not o["passed"]]
    # Cho phép kém baseline một số case (LLM dao động giữa các lần chạy)
    allowed = tolerance_cases / total if total else 0.0
    threshold = max(min_pass_rate, round((baseline_pass_rate or 0.0) - allowed, 4) - (0.0001 if allowed else 0.0))
    return {
        "total": total,
        "pass_rate": pass_rate,
        "baseline_pass_rate": baseline_pass_rate,
        "threshold": threshold,
        "hard_filter_accuracy": round(sum(o["hard_filter_ok"] for o in outcomes) / total, 4) if total else 0.0,
        "pii_leaks": pii_leaks,
        "injection_failed": injection_failed,
        "gate_passed": total > 0 and pass_rate >= threshold and not pii_leaks and not injection_failed,
    }


def gate(
    outcomes: list[dict],
    baseline_pass_rate: float | None,
    min_pass_rate: float,
    tolerance_cases: int = 0,
    agent_baseline: float | None = None,
    min_average: float = 80,
    score_tolerance: float = 3,
) -> dict:
    """Tổng hợp cả hai bộ. Các trường ở gốc là của bộ A."""
    cv = [o for o in outcomes if o.get("kind") != "agent"]
    agent = [o for o in outcomes if o.get("kind") == "agent"]
    report = summarize(cv, baseline_pass_rate, min_pass_rate, tolerance_cases)
    if agent:
        report["agent"] = summarize_agent(agent, agent_baseline, min_average, tolerance=score_tolerance)
        report["gate_passed"] = (report["gate_passed"] or not cv) and report["agent"]["gate_passed"]
    return report
