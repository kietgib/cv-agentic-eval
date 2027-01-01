"""SQL của bảng cv_scores."""

from uuid import UUID

from psycopg.types.json import Jsonb

from app.infrastructure.database import get_db_conn
from contracts.schemas import ScoringResult


def find(jd_uuid: UUID, cv_id: UUID, prompt_version: str, model_id: str) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT hard_filter_passed, total_score, band, criterion_scores_json, gaps_json, created_at
            FROM cv_scores
            WHERE jd_id = %s AND cv_id = %s AND prompt_version = %s AND model_id = %s
            """,
            (jd_uuid, cv_id, prompt_version, model_id),
        ).fetchone()


def find_latest(jd_uuid: UUID, cv_id: UUID) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT hard_filter_passed, total_score::float AS total_score, band,
                   criterion_scores_json, gaps_json, prompt_version, model_id, created_at
            FROM cv_scores
            WHERE jd_id = %s AND cv_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (jd_uuid, cv_id),
        ).fetchone()


def save(jd_uuid: UUID, result: ScoringResult) -> None:
    with get_db_conn() as conn:
        conn.execute(
            """
            INSERT INTO cv_scores (jd_id, cv_id, prompt_version, model_id, hard_filter_passed,
                                   total_score, band, criterion_scores_json, gaps_json)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (jd_id, cv_id, prompt_version, model_id) DO UPDATE SET
                hard_filter_passed = EXCLUDED.hard_filter_passed,
                total_score = EXCLUDED.total_score,
                band = EXCLUDED.band,
                criterion_scores_json = EXCLUDED.criterion_scores_json,
                gaps_json = EXCLUDED.gaps_json,
                created_at = now()
            """,
            (
                jd_uuid, result.cv_id, result.prompt_version, result.model_id,
                result.hard_filter_passed, result.total_score, result.band,
                Jsonb([c.model_dump() for c in result.criterion_scores]), Jsonb(result.gaps),
            ),
        )


def ranking(jd_uuid: UUID, limit: int) -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT s.cv_id, s.total_score::float AS total_score, s.band, s.hard_filter_passed,
                   s.gaps_json AS gaps, s.prompt_version, s.model_id, c.location,
                   c.years_experience::float AS years_experience
            FROM (
                -- đổi model hoặc prompt sẽ có nhiều dòng cho một CV: chỉ lấy lần chấm mới nhất
                SELECT DISTINCT ON (cv_id) * FROM cv_scores WHERE jd_id = %s ORDER BY cv_id, created_at DESC
            ) s JOIN candidates_cv c ON c.id = s.cv_id
            ORDER BY s.total_score DESC
            LIMIT %s
            """,
            (jd_uuid, limit),
        ).fetchall()
