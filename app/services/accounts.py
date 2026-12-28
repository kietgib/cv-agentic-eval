"""Đăng nhập, đăng ký bằng mã mời. Tài khoản HR_DEMO_* trong biến môi trường là quản trị viên."""

import secrets
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.security import hash_invite, hash_password, verify_hr_credentials, verify_password
from app.repositories import user_repository

INVITE_DAYS = 7
# Dùng khi không có tài khoản, để thời gian trả lời không lộ tên nào tồn tại
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def authenticate(username: str, password: str) -> tuple[str, str] | None:
    """Trả về (username, role) hoặc None."""
    if verify_hr_credentials(username, password):
        return settings.hr_demo_username, "admin"
    user = user_repository.find(username.lower())
    valid = verify_password(password, user["password_hash"] if user else _DUMMY_HASH)
    return (user["username"], user["role"]) if user and valid else None


def create_invite(admin: str) -> dict:
    code = secrets.token_urlsafe(18)
    expires_at = datetime.now(timezone.utc) + timedelta(days=INVITE_DAYS)
    user_repository.add_invite(hash_invite(code), admin, expires_at)
    return {"code": code, "expires_at": expires_at.isoformat()}


def register(username: str, password: str, invite_code: str) -> str:
    """Trả về 'created', 'bad_invite' hoặc 'taken'."""
    username = username.lower()
    if username == settings.hr_demo_username.lower():
        return "taken"
    return user_repository.create_with_invite(username, hash_password(password), hash_invite(invite_code))
