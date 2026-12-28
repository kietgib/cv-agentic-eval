"""Lọc cứng tất định: không gọi LLM, cùng đầu vào luôn cùng kết quả."""

from app.processing.location import normalize_location
from app.processing.text import normalize_skill, normalize_skills
from contracts.schemas import JobDescription


def evaluate_hard_filter(
    jd: JobDescription,
    years_experience: float,
    location: str | None,
    skills: list[str],
) -> list[str]:
    """Trả về danh sách lý do trượt; rỗng nghĩa là đạt."""
    reasons: list[str] = []

    if years_experience < jd.min_years_exp:
        reasons.append(f"Chưa đủ kinh nghiệm: {years_experience} năm, yêu cầu {jd.min_years_exp} năm")

    required_location = normalize_location(jd.location)
    if (
        jd.work_mode != "remote"
        and required_location
        and location
        and location.lower() not in (required_location.lower(), "remote")
    ):
        reasons.append(f"Sai địa điểm yêu cầu: {location}, cần {required_location}")

    have = set(normalize_skills(skills))
    missing = [s for s in jd.must_have_skills if normalize_skill(s) not in have]
    if missing:
        reasons.append("Thiếu kỹ năng bắt buộc: " + ", ".join(missing))

    return reasons
