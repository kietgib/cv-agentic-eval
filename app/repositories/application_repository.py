"""SQL của bảng applications và số liệu thống kê."""

from uuid import UUID

from app.infrastructure.database import get_db_conn

# Điểm mới nhất của mỗi cặp (vị trí, CV)
LATEST_SCORES = """
    SELECT DISTINCT ON (jd_id, cv_id) jd_id, cv_id, total_score::float AS total_score, band,
           hard_filter_passed, criterion_scores_json AS criterion_scores, gaps_json AS gaps
    FROM cv_scores ORDER BY jd_id, cv_id, created_at DESC
"""


def add(jd_uuid: UUID, cv_id: UUID, full_name: str, email: str, phone: str) -> None:
    # Nộp lại cùng một file cho cùng vị trí thì bỏ qua (không ghi đè thông tin người nộp trước)
    with get_db_conn() as conn:
        conn.execute(
            "INSERT INTO applications (jd_id, cv_id, full_name, email, phone) VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (jd_id, cv_id) DO NOTHING",
            (jd_uuid, cv_id, full_name, email, phone),
        )


def list_for_job(jd_uuid: UUID) -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            f"""
            SELECT a.id, a.cv_id, a.full_name, a.email, a.phone, a.status, a.created_at, c.parse_status,
                   s.total_score, s.band, s.hard_filter_passed, s.criterion_scores, s.gaps
            FROM applications a
            JOIN candidates_cv c ON c.id = a.cv_id
            LEFT JOIN ({LATEST_SCORES}) s ON s.jd_id = a.jd_id AND s.cv_id = a.cv_id
            WHERE a.jd_id = %s
            ORDER BY s.total_score DESC NULLS LAST, a.created_at DESC
            """,
            (jd_uuid,),
        ).fetchall()


def list_for_cv(cv_id: UUID) -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            f"""
            SELECT a.id, j.jd_code AS jd_id, j.title, a.full_name, a.email, a.phone, a.status,
                   s.total_score, s.band, s.criterion_scores, s.gaps
            FROM applications a
            JOIN job_descriptions j ON j.id = a.jd_id
            LEFT JOIN ({LATEST_SCORES}) s ON s.jd_id = a.jd_id AND s.cv_id = a.cv_id
            WHERE a.cv_id = %s
            ORDER BY a.created_at DESC
            """,
            (cv_id,),
        ).fetchall()


def set_status(application_id: UUID, status: str) -> bool:
    with get_db_conn() as conn:
        return conn.execute(
            "UPDATE applications SET status = %s WHERE id = %s", (status, application_id)
        ).rowcount == 1


def stats() -> dict:
    with get_db_conn() as conn:
        jobs = conn.execute(
            f"""
            SELECT j.jd_code AS jd_id, j.title, j.status, COUNT(a.id) AS applications,
                   COUNT(s.total_score) AS scored, ROUND(AVG(s.total_score)::numeric, 1)::float AS avg_score,
                   COUNT(*) FILTER (WHERE s.band = 'shortlist') AS shortlist,
                   COUNT(*) FILTER (WHERE s.band = 'borderline') AS borderline,
                   COUNT(*) FILTER (WHERE s.band = 'below_threshold') AS below_threshold
            FROM job_descriptions j
            LEFT JOIN applications a ON a.jd_id = j.id
            LEFT JOIN ({LATEST_SCORES}) s ON s.jd_id = a.jd_id AND s.cv_id = a.cv_id
            GROUP BY j.id ORDER BY j.created_at DESC
            """
        ).fetchall()
        by_day = conn.execute(
            """
            SELECT d::date AS day, COUNT(a.id) AS applications
            FROM generate_series(current_date - 13, current_date, interval '1 day') AS d
            LEFT JOIN applications a ON a.created_at::date = d::date
            GROUP BY d ORDER BY d
            """
        ).fetchall()
        agent = conn.execute(
            "SELECT COUNT(*) AS runs, COALESCE(SUM(prompt_tokens + completion_tokens), 0)::bigint AS tokens "
            "FROM agent_runs"
        ).fetchone()
    return {"jobs": jobs, "by_day": by_day, "agent": agent}
