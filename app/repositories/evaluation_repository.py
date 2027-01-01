"""SQL đọc số liệu cho trang đánh giá."""

from app.infrastructure.database import get_db_conn


def fetch_metrics_rows() -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    """(CV theo trạng thái, điểm đã chấm, lượt chạy trợ lý, phản hồi HR)."""
    with get_db_conn() as conn:
        cv_rows = conn.execute(
            """
            SELECT parse_status, COUNT(*)::int AS cnt,
                   COUNT(*) FILTER (WHERE embedding IS NOT NULL)::int AS embedded_cnt
            FROM candidates_cv
            GROUP BY parse_status
            """
        ).fetchall()

        score_rows = conn.execute(
            """
            SELECT prompt_version, model_id, hard_filter_passed, total_score::float AS total_score,
                   band, criterion_scores_json
            FROM cv_scores
            """
        ).fetchall()

        agent_rows = conn.execute(
            """
            SELECT status, model_id, steps, warnings, llm_calls,
                   prompt_tokens, completion_tokens, duration_ms
            FROM agent_runs
            """
        ).fetchall()

        feedback_rows = conn.execute(
            """
            SELECT verdict, note, created_at
            FROM feedback
            ORDER BY created_at DESC
            """
        ).fetchall()
    return cv_rows, score_rows, agent_rows, feedback_rows
