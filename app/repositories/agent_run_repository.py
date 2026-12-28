"""SQL của bảng agent_runs."""

from uuid import UUID

from psycopg.types.json import Jsonb

from app.infrastructure.database import get_db_conn


def add(run: dict) -> UUID:
    with get_db_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO agent_runs (username, question, answer, status, model_id, steps, warnings,
                                    llm_calls, prompt_tokens, completion_tokens, duration_ms)
            VALUES (%(username)s, %(question)s, %(answer)s, %(status)s, %(model_id)s, %(steps)s, %(warnings)s,
                    %(llm_calls)s, %(prompt_tokens)s, %(completion_tokens)s, %(duration_ms)s)
            RETURNING id
            """,
            {**run, "steps": Jsonb(run["steps"]), "warnings": Jsonb(run["warnings"])},
        ).fetchone()
    return row["id"]


def list_recent(limit: int) -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            "SELECT * FROM agent_runs ORDER BY created_at DESC LIMIT %s", (limit,)
        ).fetchall()
