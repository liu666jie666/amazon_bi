from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel
from pydantic import Field

RateDecimal = Annotated[Decimal, Field(max_digits=18, decimal_places=6)]


class ExchangeRateCreateRequest(BaseModel):
    period_month: date
    source_currency: str = Field(min_length=1, max_length=16)
    target_currency: str = Field(default="USD", min_length=1, max_length=16)
    rate_value: RateDecimal = Field(gt=0)
    status: str = Field(default="ENABLED", min_length=1, max_length=32)
    remark: str | None = None


class ExchangeRateUpdateRequest(BaseModel):
    period_month: date | None = None
    source_currency: str | None = Field(default=None, min_length=1, max_length=16)
    target_currency: str | None = Field(default=None, min_length=1, max_length=16)
    rate_value: RateDecimal | None = Field(default=None, gt=0)
    status: str | None = Field(default=None, min_length=1, max_length=32)
    remark: str | None = None
