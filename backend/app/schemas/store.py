from pydantic import BaseModel
from pydantic import Field


class StoreCreateRequest(BaseModel):
    store_code: str = Field(min_length=1, max_length=64)
    store_name: str = Field(min_length=1, max_length=128)
    marketplace: str = Field(min_length=1, max_length=32)
    country_code: str | None = Field(default=None, max_length=16)
    currency_code: str | None = Field(default=None, max_length=16)
    timezone: str | None = Field(default=None, max_length=64)
    owner_user_id: int | None = None
    status: str = Field(default="ENABLED", max_length=32)
    remark: str | None = None


class StoreUpdateRequest(BaseModel):
    store_name: str | None = Field(default=None, min_length=1, max_length=128)
    marketplace: str | None = Field(default=None, min_length=1, max_length=32)
    country_code: str | None = Field(default=None, max_length=16)
    currency_code: str | None = Field(default=None, max_length=16)
    timezone: str | None = Field(default=None, max_length=64)
    owner_user_id: int | None = None
    status: str | None = Field(default=None, max_length=32)
    remark: str | None = None


class StoreGrantRequest(BaseModel):
    user_id: int
    role_in_store: str | None = Field(default=None, max_length=64)
    can_import: int = Field(default=0, ge=0, le=1)
    can_view_finance: int = Field(default=1, ge=0, le=1)
    status: str = Field(default="ENABLED", max_length=32)


class StoreGrantUpdateRequest(BaseModel):
    role_in_store: str | None = Field(default=None, max_length=64)
    can_import: int | None = Field(default=None, ge=0, le=1)
    can_view_finance: int | None = Field(default=None, ge=0, le=1)
    status: str | None = Field(default=None, max_length=32)


class StoreCleanRequest(BaseModel):
    delete_store: bool = False
