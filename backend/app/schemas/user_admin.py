from pydantic import BaseModel
from pydantic import Field


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=6, max_length=128)
    real_name: str | None = Field(default=None, max_length=128)
    email: str | None = Field(default=None, max_length=128)
    mobile: str | None = Field(default=None, max_length=32)
    status: str = Field(default="ENABLED", max_length=32)


class UserUpdateRequest(BaseModel):
    real_name: str | None = Field(default=None, max_length=128)
    email: str | None = Field(default=None, max_length=128)
    mobile: str | None = Field(default=None, max_length=32)
    password: str | None = Field(default=None, min_length=6, max_length=128)


class UserStatusPatchRequest(BaseModel):
    status: str = Field(max_length=32)


class UserRoleAssignRequest(BaseModel):
    role_codes: list[str]


class UserStoreItem(BaseModel):
    store_id: int
    role_in_store: str | None = Field(default=None, max_length=64)
    can_import: int = Field(default=0, ge=0, le=1)
    can_view_finance: int = Field(default=1, ge=0, le=1)
    status: str = Field(default="ENABLED", max_length=32)


class UserStoreAssignRequest(BaseModel):
    stores: list[UserStoreItem]
