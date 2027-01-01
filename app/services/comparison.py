"""So sánh điểm và tiêu chí giữa các ứng viên nổi bật cho một vị trí."""

from app.core.errors import NotFoundError
from app.repositories import application_repository, cv_repository, jd_repository


def compare_top_candidates(
    jd_id: str,
    *,
    top_n: int = 5,
    min_score: float = 0.0,
) -> dict:
    """Trả về bảng so sánh top N ứng viên đã chấm điểm cho JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy vị trí")
    jd_uuid, jd = found

    applications = application_repository.list_for_job(jd_uuid)
    scored = [
        app for app in applications
        if app.get("total_score") is not None and float(app["total_score"]) >= min_score
    ]
    scored.sort(key=lambda item: float(item["total_score"]), reverse=True)
    selected = scored[:top_n]

    rubric_meta = [
        {"criterion_id": c.criterion_id, "name": c.name, "weight": c.weight}
        for c in jd.rubric
    ]

    # Tìm điểm raw cao nhất cho từng tiêu chí trong nhóm đang so sánh
    best_per_criterion: dict[str, float] = {}
    for item in selected:
        for crit in item.get("criterion_scores") or []:
            cid = crit["criterion_id"]
            raw = float(crit.get("raw_score", 0))
            if raw > best_per_criterion.get(cid, 0.0):
                best_per_criterion[cid] = raw

    top_score = float(selected[0]["total_score"]) if selected else 0.0
    candidates: list[dict] = []

    for idx, app in enumerate(selected, start=1):
        cv_id = app["cv_id"]
        profile = cv_repository.get_profile(cv_id) or {}
        by_crit = {c["criterion_id"]: c for c in (app.get("criterion_scores") or [])}

        criteria_rows = []
        best_in: list[str] = []
        for r in rubric_meta:
            cid = r["criterion_id"]
            c_score = by_crit.get(cid)
            raw = float(c_score["raw_score"]) if c_score else 0.0
            is_best = raw > 0 and raw >= best_per_criterion.get(cid, 0.0)
            if is_best:
                best_in.append(r["name"])
            criteria_rows.append(
                {
                    "criterion_id": cid,
                    "name": r["name"],
                    "weight": r["weight"],
                    "raw_score": raw,
                    "weighted_score": float(c_score.get("weighted_score", 0.0)) if c_score else 0.0,
                    "evidence_snippet": (c_score.get("evidence_snippet") or "") if c_score else "",
                    "grounding_verified": bool(c_score.get("grounding_verified", False)) if c_score else False,
                    "is_best": is_best,
                }
            )

        total_score = float(app["total_score"])
        candidates.append(
            {
                "rank": idx,
                "application_id": app["id"],
                "cv_id": cv_id,
                "full_name": app["full_name"],
                "status": app["status"],
                "total_score": total_score,
                "delta_from_top": round(total_score - top_score, 2),
                "band": app["band"],
                "hard_filter_passed": bool(app.get("hard_filter_passed", False)),
                "years_experience": profile.get("years_experience"),
                "location": profile.get("location"),
                "skills": profile.get("skills") or [],
                "criteria": criteria_rows,
                "best_in_criteria": best_in,
                "gaps": app.get("gaps") or [],
            }
        )

    return {
        "jd_id": jd.jd_id,
        "jd_title": jd.title,
        "rubric": rubric_meta,
        "total_scored": len(scored),
        "candidates": candidates,
    }
