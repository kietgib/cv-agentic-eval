"""Tạo schema và chạy migration còn thiếu. Dùng: uv run python -m scripts.migrate

Chỉ cần DATABASE_URL (chạy riêng cho từng nhánh NeonDB: dev và main).
"""

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

DB_DIR = Path(__file__).resolve().parents[1] / "db"


def migrate(database_url: str) -> list[str]:
    applied: list[str] = []
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations").fetchall()}
        # DB đã tạo bằng schema.sql từ trước thì chỉ ghi nhận, không chạy lại
        if "schema.sql" not in done and conn.execute("SELECT to_regclass('candidates_cv')").fetchone()[0]:
            conn.execute("INSERT INTO schema_migrations (name) VALUES ('schema.sql')")
            done.add("schema.sql")
        for path in [DB_DIR / "schema.sql", *sorted((DB_DIR / "migrations").glob("*.sql"))]:
            if path.name in done:
                continue
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
            applied.append(path.name)
    return applied


if __name__ == "__main__":
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Thiếu DATABASE_URL")
    print("Đã chạy:", migrate(url) or "không có gì mới")
