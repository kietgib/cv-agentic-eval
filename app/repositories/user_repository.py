"""SQL của bảng users và invites."""

from datetime import datetime

from app.infrastructure.database import get_db_conn


def find(username: str) -> dict | None:
    with get_db_conn() as conn:
        return conn.execute(
            "SELECT username, password_hash, role FROM users WHERE username = %s", (username,)
        ).fetchone()


def list_all() -> list[dict]:
    with get_db_conn() as conn:
        return conn.execute("SELECT username, role, created_at FROM users ORDER BY created_at").fetchall()


def add_invite(code_hash: str, created_by: str, expires_at: datetime) -> None:
    with get_db_conn() as conn:
        conn.execute(
            "INSERT INTO invites (code_hash, created_by, expires_at) VALUES (%s, %s, %s)",
            (code_hash, created_by, expires_at),
        )


def create_with_invite(username: str, password_hash: str, code_hash: str) -> str:
    """Trả về 'created', 'bad_invite' hoặc 'taken'. Mã mời và tài khoản đi trong một transaction."""
    with get_db_conn() as conn:
        invite = conn.execute(
            "SELECT id FROM invites WHERE code_hash = %s AND used_at IS NULL AND expires_at > now() FOR UPDATE",
            (code_hash,),
        ).fetchone()
        if not invite:
            return "bad_invite"
        created = conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s) "
            "ON CONFLICT (username) DO NOTHING RETURNING id",
            (username, password_hash),
        ).fetchone()
        if not created:
            return "taken"
        conn.execute("UPDATE invites SET used_at = now(), used_by = %s WHERE id = %s", (username, invite["id"]))
    return "created"
