"""Kiểm tra kết nối/schema NeonDB. Dùng: uv run python -m scripts.check_neondb [--init]"""

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv()

db_url = os.environ.get("DATABASE_URL")
if not db_url or "USER:PASSWORD" in db_url:
    sys.exit("Chưa điền DATABASE_URL thật vào file .env")

schema_path = Path("db/schema.sql")
apply_schema = "--init" in sys.argv

with psycopg.connect(db_url, autocommit=True) as conn:
    version = conn.execute("SELECT version()").fetchone()[0]
    print("Kết nối OK:", version.split(",")[0])

    if apply_schema:
        sql = schema_path.read_text(encoding="utf-8")
        with conn.transaction():
            conn.execute(sql)
        print(f"Đã chạy xong {schema_path}")

    exts = [
        r[0]
        for r in conn.execute(
            "SELECT extname FROM pg_extension "
            "WHERE extname IN ('vector') ORDER BY extname"
        ).fetchall()
    ]
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' ORDER BY table_name"
        ).fetchall()
    ]
    indexes = [
        r[0]
        for r in conn.execute(
            "SELECT indexname FROM pg_indexes "
            "WHERE schemaname = 'public' AND indexname LIKE 'idx_%' "
            "ORDER BY indexname"
        ).fetchall()
    ]

    print("Extensions:", exts)
    print("Tables:", tables)
    print("Custom indexes:", indexes)

    missing_exts = sorted({"vector"} - set(exts))
    missing_tables = sorted(
        {"candidates_cv", "cv_scores", "job_descriptions"} - set(tables)
    )
    missing_indexes = sorted(
        {
            "idx_cv_embedding_hnsw",
            "idx_cv_location_exp",
            "idx_cv_skills_gin",
            "idx_cv_tsv_gin",
            "idx_scores_jd_rank",
        }
        - set(indexes)
    )

    if missing_exts or missing_tables or missing_indexes:
        print(
            "Còn thiếu ->",
            {
                "extensions": missing_exts,
                "tables": missing_tables,
                "indexes": missing_indexes,
            },
        )
        sys.exit(1)

    vec_test = conn.execute("SELECT '[0.1,0.2,0.3]'::vector").fetchone()[0]
    uuid_test = conn.execute("SELECT gen_random_uuid()").fetchone()[0]
    print("NeonDB OK -> vector:", vec_test, "| uuid:", uuid_test)
