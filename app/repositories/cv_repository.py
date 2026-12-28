"""Toàn bộ SQL của bảng candidates_cv."""

from uuid import UUID

from psycopg.types.json import Jsonb

from app.infrastructure.database import get_db_conn
from app.schemas.cv import HardFilterRequest


def find_by_hash(sha256_hash: str) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT id, sha256_hash, r2_object_key, parse_status, created_at
            FROM candidates_cv
            WHERE sha256_hash = %s
            """,
            (sha256_hash,),
        ).fetchone()


def insert_pending(sha256_hash: str, r2_key: str) -> tuple[dict, bool]:
    """Trả về (row, created). created=False khi request khác đã chèn cùng hash."""
    with get_db_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO candidates_cv (
                sha256_hash,
                r2_object_key,
                masked_text,
                parsed_json,
                parse_status
            )
            VALUES (%s, %s, %s, %s, 'pending')
            ON CONFLICT (sha256_hash) DO NOTHING
            RETURNING id, sha256_hash, r2_object_key, parse_status, created_at
            """,
            (sha256_hash, r2_key, "", Jsonb({})),
        ).fetchone()
        if row is not None:
            return row, True
        row = conn.execute(
            """
            SELECT id, sha256_hash, r2_object_key, parse_status, created_at
            FROM candidates_cv
            WHERE sha256_hash = %s
            """,
            (sha256_hash,),
        ).fetchone()
        return row, False


def get_for_ingestion(cv_id: UUID) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT id, r2_object_key, parse_status, years_experience, location, parsed_json
            FROM candidates_cv
            WHERE id = %s
            """,
            (cv_id,),
        ).fetchone()


def get_object_key(cv_id: UUID) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            """SELECT id, r2_object_key FROM candidates_cv WHERE id = %s""",
            (cv_id,),
        ).fetchone()


def list_recent(limit: int) -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT id, sha256_hash, r2_object_key, parse_status,
                   years_experience, location, created_at
            FROM candidates_cv
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def set_parse_status(cv_id: UUID, parse_status: str) -> None:
    with get_db_conn() as conn:
        conn.execute(
            "UPDATE candidates_cv SET parse_status = %s WHERE id = %s",
            (parse_status, cv_id),
        )


def _vector_literal(vector: list[float] | None) -> str | None:
    return None if vector is None else "[" + ",".join(f"{x:.8f}" for x in vector) + "]"


def save_parsed(
    cv_id: UUID,
    masked_text: str,
    payload: dict,
    years_experience: float,
    location: str | None,
    *,
    skills: list[str],
    education_level: str | None,
    search_text: str,
    embedding: list[float] | None,
    embedding_model: str | None,
) -> None:
    with get_db_conn() as conn:
        conn.execute(
            """
            UPDATE candidates_cv
            SET masked_text = %s,
                parsed_json = %s,
                years_experience = %s,
                location = %s,
                skills = %s,
                education_level = %s,
                search_text = %s,
                embedding = %s::vector,
                embedding_model = %s,
                embedded_at = CASE WHEN %s::text IS NULL THEN NULL ELSE now() END,
                parse_status = 'parsed'
            WHERE id = %s
            """,
            (
                masked_text,
                Jsonb(payload),
                years_experience,
                location,
                skills,
                education_level,
                search_text,
                _vector_literal(embedding),
                embedding_model,
                embedding_model,
                cv_id,
            ),
        )


def mark_needs_review(cv_id: UUID) -> None:
    """Còn sót PII: xoá nội dung đã lưu trước đó, không đưa vào tìm kiếm hay chấm điểm."""
    with get_db_conn() as conn:
        conn.execute(
            """
            UPDATE candidates_cv
            SET parse_status = 'needs_review', masked_text = '', parsed_json = '{}'::jsonb,
                search_text = '', skills = '{}', embedding = NULL
            WHERE id = %s
            """,
            (cv_id,),
        )


def get_for_screening(cv_ids: list[UUID] | None, limit: int) -> list[dict]:
    columns = "id, sha256_hash, parse_status, years_experience, location, skills, masked_text, parsed_json"
    with get_db_conn() as conn:
        if cv_ids:
            return conn.execute(
                f"SELECT {columns} FROM candidates_cv WHERE id = ANY(%s)", (cv_ids,)
            ).fetchall()
        return conn.execute(
            f"SELECT {columns} FROM candidates_cv WHERE parse_status = 'parsed' "
            "ORDER BY created_at DESC LIMIT %s",
            (limit,),
        ).fetchall()


def get_profile(cv_id: UUID) -> dict | None:
    """Hồ sơ đã che PII, dùng cho trợ lý."""
    with get_db_conn() as conn:
        return conn.execute(
            """
            SELECT id, parse_status, years_experience::float AS years_experience, location,
                   education_level, skills, parsed_json
            FROM candidates_cv WHERE id = %s
            """,
            (cv_id,),
        ).fetchone()


def list_all_parsed() -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute(
            "SELECT id, masked_text, parsed_json, location, years_experience "
            "FROM candidates_cv WHERE parse_status = 'parsed'"
        ).fetchall()


def hybrid_search(
    tsquery: str,
    embedding: list[float] | None,
    min_years: float | None,
    location: str | None,
    limit: int,
) -> list[dict]:
    """Gộp thứ hạng full-text và vector bằng Reciprocal Rank Fusion."""
    params = {
        "q": tsquery,
        "v": _vector_literal(embedding),
        "years": min_years,
        "loc": location,
        "limit": limit,
    }
    sql = """
        WITH base AS (
            SELECT id, search_tsv, embedding FROM candidates_cv
            WHERE parse_status = 'parsed'
              AND (%(years)s::numeric IS NULL OR years_experience >= %(years)s::numeric)
              AND (%(loc)s::text IS NULL OR LOWER(location) = LOWER(%(loc)s::text))
        ),
        lexical AS (
            SELECT id, row_number() OVER (ORDER BY ts_rank(search_tsv, q) DESC) AS rank
            FROM base, to_tsquery('simple', %(q)s) AS q
            WHERE search_tsv @@ q
            LIMIT 50
        ),
        semantic AS (
            SELECT id, row_number() OVER (ORDER BY embedding <=> %(v)s::vector) AS rank
            FROM base
            WHERE %(v)s::text IS NOT NULL AND embedding IS NOT NULL
            ORDER BY embedding <=> %(v)s::vector
            LIMIT 50
        ),
        fused AS (
            SELECT id, SUM(1.0 / (60 + rank)) AS score
            FROM (SELECT * FROM lexical UNION ALL SELECT * FROM semantic) AS ranked
            GROUP BY id
        )
        SELECT c.id, c.years_experience, c.location, c.skills,
               c.parsed_json->>'summary' AS summary,
               ROUND(f.score, 5)::float AS score
        FROM fused f JOIN candidates_cv c ON c.id = f.id
        ORDER BY f.score DESC, c.created_at DESC
        LIMIT %(limit)s
    """
    with get_db_conn() as conn:
        return conn.execute(sql, params).fetchall()


def filter_parsed(
    criteria: HardFilterRequest,
    location: str | None,
    skills: list[str],
) -> list[dict]:
    conditions = ["parse_status = 'parsed'"]
    params: list = []

    if criteria.min_years_experience is not None:
        conditions.append("COALESCE(years_experience, 0) >= %s")
        params.append(criteria.min_years_experience)

    if location:
        if criteria.include_remote and location.lower() != "remote":
            conditions.append("(LOWER(location) = LOWER(%s) OR LOWER(location) = 'remote')")
            params.append(location)
        else:
            conditions.append("LOWER(location) = LOWER(%s)")
            params.append(location)

    if skills:
        skills_array_expr = (
            "CASE WHEN jsonb_typeof(parsed_json->'skills') = 'array' "
            "THEN parsed_json->'skills' ELSE '[]'::jsonb END"
        )
        if criteria.skill_match_mode == "all":
            for skill in skills:
                conditions.append(
                    f"EXISTS (SELECT 1 FROM jsonb_array_elements_text({skills_array_expr}) AS s WHERE LOWER(s) = %s)"
                )
                params.append(skill)
        else:
            conditions.append(
                f"EXISTS (SELECT 1 FROM jsonb_array_elements_text({skills_array_expr}) AS s WHERE LOWER(s) = ANY(%s))"
            )
            params.append(skills)

    params.append(criteria.limit)
    sql = f"""
        SELECT id, sha256_hash, parse_status, years_experience, location,
               parsed_json->'skills' AS skills,
               parsed_json->'summary' AS summary,
               created_at
        FROM candidates_cv
        WHERE {' AND '.join(conditions)}
        ORDER BY years_experience DESC NULLS LAST, created_at DESC
        LIMIT %s
    """
    with get_db_conn() as conn:
        return conn.execute(sql, params).fetchall()
