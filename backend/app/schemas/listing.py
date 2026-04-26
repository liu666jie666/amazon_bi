from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel
from pydantic import Field

MoneyDecimal = Annotated[Decimal, Field(max_digits=18)]


class ListingCreateRequest(BaseModel):
    store_id: int
    asin: str = Field(min_length=1, max_length=64)
    sku: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=500)
    models_raw: str | None = None
    spec_id: int | None = None
    unit_product_cost: MoneyDecimal | None = None
    unit_intl_fee: MoneyDecimal | None = None
    weight: MoneyDecimal | None = None
    match_status: str = Field(default="UNMATCHED", min_length=1, max_length=32)
    status: str = Field(default="ENABLED", min_length=1, max_length=32)


class ListingUpdateRequest(BaseModel):
    asin: str | None = Field(default=None, min_length=1, max_length=64)
    sku: str | None = Field(default=None, min_length=1, max_length=128)
    title: str | None = Field(default=None, min_length=1, max_length=500)
    models_raw: str | None = None
    spec_id: int | None = None
    unit_product_cost: MoneyDecimal | None = None
    unit_intl_fee: MoneyDecimal | None = None
    weight: MoneyDecimal | None = None
    match_status: str | None = Field(default=None, min_length=1, max_length=32)
    status: str | None = Field(default=None, min_length=1, max_length=32)


class ListingBatchUpdateRequest(BaseModel):
    ids: list[int] = Field(min_length=1)
    spec_id: int | None = None
    unit_product_cost: MoneyDecimal | None = None
    unit_intl_fee: MoneyDecimal | None = None
    weight: MoneyDecimal | None = None
    match_status: str | None = Field(default=None, min_length=1, max_length=32)
    status: str | None = Field(default=None, min_length=1, max_length=32)


class ListingBatchDeleteRequest(BaseModel):
    ids: list[int] = Field(min_length=1)
