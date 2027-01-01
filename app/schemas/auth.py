"""Request/response đăng nhập."""

from pydantic import BaseModel, Field

from app.core.security import TOKEN_EXPIRE_HOURS
from app.schemas.base import CredentialRequest


class LoginRequest(CredentialRequest):
    username: str = Field(..., max_length=100)
    password: str = Field(..., max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    role: str = "hr"
    token_type: str = "bearer"
    expires_in_seconds: int = TOKEN_EXPIRE_HOURS * 3600


class RegisterRequest(CredentialRequest):
    username: str = Field(..., min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(..., min_length=8, max_length=128)
    invite_code: str = Field(..., min_length=8, max_length=100)
