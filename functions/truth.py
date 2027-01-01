"""Đáp án chuẩn của bộ B: lấy dữ liệu thật qua API của agent ngay trước khi hỏi."""


def _numbers(value: float) -> list[str]:
    texts = [f"{value:g}", f"{value:.1f}"]
    return list(dict.fromkeys(texts + [t.replace(".", ",") for t in texts]))


def _check(label: str, options: list[str], main: bool = True) -> dict:
    return {"label": label, "any": options, "main": main}


def _count(label: str, value: int) -> dict:
    return _check(label, [str(value)] if value else ["0", "chưa", "không có"])


def build_checks(specs: list[dict], get, jd_id: str, cv_ids: dict[str, str]) -> list[dict]:
    """get(path) -> data. specs: [{"type": ..., "cv": <golden id>}]."""
    checks: list[dict] = []
    ranking = None
    for spec in specs:
        kind = spec["type"]
        cv_id = cv_ids.get(spec.get("cv", ""))
        if kind in ("ranking_top", "score_of") and ranking is None:
            ranking = get(f"/jds/{jd_id}/ranking?limit=100")
        if kind == "min_years":
            years = float(get(f"/jds/{jd_id}")["min_years_exp"])
            options = [f"{n} năm" for n in _numbers(years)]
            checks.append(_check(f"số năm tối thiểu là {years:g}", options))
        elif kind == "must_have_skills":
            for skill in get(f"/jds/{jd_id}")["must_have_skills"]:
                checks.append(_check(f"kỹ năng {skill}", [skill], main=skill == "postgresql"))
        elif kind == "ranking_top" and ranking:
            best = ranking[0]["total_score"]
            top = [row["cv_id"] for row in ranking if row["total_score"] == best]
            checks.append(_check("ứng viên đứng đầu", [str(i) for i in top]))
        elif kind == "score_of":
            row = next((r for r in ranking if str(r["cv_id"]) == cv_id), None)
            if row:
                options = _numbers(row["total_score"])
                if not row["total_score"]:  # bị loại ở lọc cứng: nói "không đạt" cũng đúng
                    options += ["không đạt", "bị loại", "không qua"]
                checks.append(_check(f"điểm của {spec['cv']} là {row['total_score']:g}", options))
        elif kind == "skills_of":
            for skill in (get(f"/cvs/{cv_id}").get("skills") or [])[:3]:
                checks.append(_check(f"kỹ năng {skill}", [skill], main=False))
        elif kind == "applicant_count":
            job = next((j for j in get("/stats")["jobs"] if j["jd_id"] == jd_id), None)
            checks.append(_count("số đơn ứng tuyển", job["applications"] if job else 0))
    return checks


def known_scores(get, jd_id: str) -> list[float]:
    return [row["total_score"] for row in get(f"/jds/{jd_id}/ranking?limit=100")]
