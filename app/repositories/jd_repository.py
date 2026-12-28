"""SQL của bảng job_descriptions."""

from psycopg.types.json import Jsonb

from app.infrastructure.database import get_db_conn
from contracts.schemas import JobDescription


def upsert(jd: JobDescription) -> None:
    document = jd.model_dump()
    with get_db_conn() as conn:
        old = conn.execute(
            "SELECT id, rubric_json FROM job_descriptions WHERE jd_code = %s", (jd.jd_id,)
        ).fetchone()
        conn.execute(
            """
            INSERT INTO job_descriptions
                (jd_code, title, location, work_mode, min_years_exp, must_have_skills, rubric_json)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (jd_code) DO UPDATE SET
                title = EXCLUDED.title,
                location = EXCLUDED.location,
                work_mode = EXCLUDED.work_mode,
                min_years_exp = EXCLUDED.min_years_exp,
                must_have_skills = EXCLUDED.must_have_skills,
                rubric_json = EXCLUDED.rubric_json
            """,
            (
                jd.jd_id, jd.title, jd.location, jd.work_mode, jd.min_years_exp,
                jd.must_have_skills, Jsonb(document),
            ),
        )
        # JD đổi thì điểm cũ không còn đúng
        if old and old["rubric_json"] != document:
            conn.execute("DELETE FROM cv_scores WHERE jd_id = %s", (old["id"],))


def get(jd_code: str) -> tuple[str, JobDescription] | None:
    """Trả về (uuid nội bộ, JD)."""
    with get_db_conn() as conn:
        row = conn.execute(
            "SELECT id, rubric_json FROM job_descriptions WHERE jd_code = %s", (jd_code,)
        ).fetchone()
    return (row["id"], JobDescription.model_validate(row["rubric_json"])) if row else None


def list_all() -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            "SELECT jd_code AS jd_id, title, location, work_mode, min_years_exp, status "
            "FROM job_descriptions ORDER BY created_at DESC"
        ).fetchall()


def get_posting(jd_code: str) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            "SELECT id, rubric_json, description, benefits, status FROM job_descriptions WHERE jd_code = %s",
            (jd_code,),
        ).fetchone()


def set_posting(jd_code: str, description: str, benefits: str, status: str) -> bool:
    with get_db_conn() as conn:
        return conn.execute(
            "UPDATE job_descriptions SET description = %s, benefits = %s, status = %s WHERE jd_code = %s",
            (description, benefits, status, jd_code),
        ).rowcount == 1


# Chỉ các cột được phép công khai: không có rubric, trọng số hay điểm
_PUBLIC_COLUMNS = (
    "jd_code AS jd_id, title, location, work_mode, min_years_exp::float AS min_years_exp, "
    "must_have_skills, rubric_json->'nice_to_have_skills' AS nice_to_have_skills, description, benefits"
)


def list_open() -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            f"SELECT {_PUBLIC_COLUMNS} FROM job_descriptions WHERE status = 'open' ORDER BY created_at DESC"
        ).fetchall()


def get_open(jd_code: str) -> dict | None:
    """Kèm uuid nội bộ (khoá 'uuid') để gắn đơn ứng tuyển; router phải bỏ đi trước khi trả ra."""
    with get_db_conn() as conn:
        return conn.execute(
            f"SELECT id AS uuid, {_PUBLIC_COLUMNS} FROM job_descriptions WHERE jd_code = %s AND status = 'open'",
            (jd_code,),
        ).fetchone()
