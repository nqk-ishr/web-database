"""Schema quản lý danh mục (quản trị viên). Model Update*: chỉ các trường được gửi mới bị đổi."""
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

CODE = r"^[A-Za-z0-9._-]+$"
MAX_MONEY = 999_999_999_999


class CatalogModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class NewVehicleType(CatalogModel):
    name: str = Field(min_length=1, max_length=100)
    usage_purpose: str = Field(min_length=1, max_length=50)          # CSDL: NOT NULL, VARCHAR(50)


class UpdateVehicleType(CatalogModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    usage_purpose: Optional[str] = Field(default=None, min_length=1, max_length=50)


class NewViolationType(CatalogModel):
    code: str = Field(min_length=1, max_length=40, pattern=CODE)
    description: str = Field(min_length=1, max_length=300)
    min_fine: int = Field(ge=0, le=MAX_MONEY)
    max_fine: int = Field(ge=0, le=MAX_MONEY)


class UpdateViolationType(CatalogModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=40, pattern=CODE)
    description: Optional[str] = Field(default=None, min_length=1, max_length=300)
    min_fine: Optional[int] = Field(default=None, ge=0, le=MAX_MONEY)
    max_fine: Optional[int] = Field(default=None, ge=0, le=MAX_MONEY)
    is_active: Optional[bool] = None


class NewCamera(CatalogModel):
    code: str = Field(min_length=1, max_length=30, pattern=CODE)
    location_name: str = Field(min_length=1, max_length=200)


class UpdateCamera(CatalogModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=30, pattern=CODE)
    location_name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class NewInsurer(CatalogModel):
    code: str = Field(min_length=1, max_length=30, pattern=CODE)
    name: str = Field(min_length=1, max_length=150)


class UpdateInsurer(CatalogModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=30, pattern=CODE)
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    is_active: Optional[bool] = None


class NewProduct(CatalogModel):
    insurer_id: int = Field(ge=1, le=2_147_483_647)                   # INT
    vehicle_type_id: int = Field(ge=1, le=32_767)                     # SMALLINT
    name: str = Field(min_length=1, max_length=150)
    premium: int = Field(gt=0, le=MAX_MONEY)
    term_months: int = Field(ge=1, le=36)
    liability_limit: int = Field(gt=0, le=MAX_MONEY)
    includes_theft: bool = False


class UpdateProduct(CatalogModel):
    insurer_id: Optional[int] = Field(default=None, ge=1, le=2_147_483_647)
    vehicle_type_id: Optional[int] = Field(default=None, ge=1, le=32_767)
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    premium: Optional[int] = Field(default=None, gt=0, le=MAX_MONEY)
    term_months: Optional[int] = Field(default=None, ge=1, le=36)
    liability_limit: Optional[int] = Field(default=None, gt=0, le=MAX_MONEY)
    includes_theft: Optional[bool] = None
    is_active: Optional[bool] = None
