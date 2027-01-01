"""Kết nối NeonDB (PostgreSQL)."""

import time

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings


def get_db_conn() -> psycopg.Connection:
    """Open a PostgreSQL connection with a single retry for Neon cold-start wakeups."""
    last_exc: psycopg.OperationalError | None = None
    for attempt in range(2):
        try:
            return psycopg.connect(
                settings.database_url,
                row_factory=dict_row,
                connect_timeout=15,
            )
        except psycopg.OperationalError as exc:
            last_exc = exc
            if attempt == 0:
                time.sleep(0.5)
    assert last_exc is not None
    raise last_exc
