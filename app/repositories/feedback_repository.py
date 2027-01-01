"""SQL của bảng feedback."""

from uuid import UUID

from app.infrastructure.database import get_db_conn


def add(jd_uuid: UUID, cv_id: UUID, verdict: str, note: str) -> UUID:
    with get_db_conn() as conn:
        return conn.execute(
            "INSERT INTO feedback (jd_id, cv_id, verdict, note) VALUES (%s, %s, %s, %s) RETURNING id",
            (jd_uuid, cv_id, verdict, note),
        ).fetchone()["id"]


def pending_bad_matches() -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT f.id, f.note, j.jd_code, c.masked_text
            FROM feedback f
            JOIN job_descriptions j ON j.id = f.jd_id
            JOIN candidates_cv c ON c.id = f.cv_id
            WHERE f.verdict = 'bad_match' AND f.exported_at IS NULL AND c.parse_status = 'parsed'
            ORDER BY f.created_at
            """
        ).fetchall()


def mark_exported(feedback_id: UUID) -> None:
    with get_db_conn() as conn:
        conn.execute("UPDATE feedback SET exported_at = now() WHERE id = %s", (feedback_id,))
