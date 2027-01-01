"""Đăng nhập, đăng ký HR, mã mời."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import require_admin, require_hr_user
from app.api.rate_limit import check, limit
from app.core.security import create_access_token
from app.repositories import user_repository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.services import accounts

router = APIRouter(prefix="/auth")


@router.post("/token", response_model=TokenResponse, dependencies=[Depends(limit("login", 10, 300))])
def login(payload: LoginRequest) -> TokenResponse:
    # Chặn dò mật khẩu một tài khoản từ nhiều địa chỉ IP
    check(f"login-name:{payload.username.lower()}", 30, 900)
    found = accounts.authenticate(payload.username, payload.password)
    if not found:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sai tài khoản hoặc mật khẩu")
    username, role = found
    return TokenResponse(access_token=create_access_token(username, role), role=role)


@router.post("/register", status_code=201, dependencies=[Depends(limit("register", 5, 600))])
def register(payload: RegisterRequest) -> dict:
    outcome = accounts.register(payload.username, payload.password, payload.invite_code)
    if outcome == "bad_invite":
        raise HTTPException(status_code=400, detail="Mã mời không đúng, đã dùng hoặc hết hạn")
    if outcome == "taken":
        raise HTTPException(status_code=409, detail="Tên đăng nhập đã tồn tại")
    return {"status": "created"}


@router.get("/me")
def me(user: dict = Depends(require_hr_user)) -> dict:
    return {"username": user["sub"], "role": user.get("role", "hr")}


@router.post("/invites", status_code=201)
def create_invite(user: dict = Depends(require_admin)) -> dict:
    return accounts.create_invite(user["sub"])


@router.get("/users")
def list_users(_user: dict = Depends(require_admin)) -> list[dict]:
    return user_repository.list_all()
