"""Chuẩn hoá dữ liệu gửi lên: cắt khoảng trắng thừa và từ chối trường lạ."""

from pydantic import BaseModel, ConfigDict


class ApiRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class CredentialRequest(BaseModel):
    """Riêng đăng nhập/đăng ký: không tự sửa mật khẩu người dùng nhập."""

    model_config = ConfigDict(extra="forbid")
