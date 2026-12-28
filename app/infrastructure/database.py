"""Kết nối NeonDB (PostgreSQL)."""

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings


def get_db_conn() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, row_factory=dict_row)
