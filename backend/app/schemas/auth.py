"""Schema xác thực."""
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)
    # Cổng đang đăng nhập: "owner" (web chủ xe) hoặc "staff" (web quản lý). Bỏ trống = không kiểm tra cổng.
    portal: Optional[Literal["owner", "staff"]] = None


class Register(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=1, max_length=150)
    citizen_id: str = Field(pattern=r"^[0-9]{9,12}$")
    phone: Optional[str] = Field(default=None, max_length=20)
    email: Optional[str] = Field(default=None, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ChangePassword(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=72)
