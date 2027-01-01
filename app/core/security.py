"""Tạo/kiểm tra JWT, băm mật khẩu và tài khoản quản trị từ biến môi trường (không phụ thuộc FastAPI)."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings

ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 8


def create_access_token(subject: str, role: str = "hr") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=TOKEN_EXPIRE_HOURS)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})


def verify_hr_credentials(username: str, password: str) -> bool:
    user_ok = hmac.compare_digest(username.encode(), settings.hr_demo_username.encode())
    pass_ok = hmac.compare_digest(password.encode(), settings.hr_demo_password.encode())
    return user_ok and pass_ok


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    _, salt, digest = stored.split("$")
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    return hmac.compare_digest(actual.hex(), digest)


def hash_invite(code: str) -> str:
    return hashlib.sha256(code.strip().encode()).hexdigest()
