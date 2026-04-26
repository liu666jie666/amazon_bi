from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel
from pydantic import Field

MoneyDecimal = Annotated[Decimal, Field(max_digits=18)]


class SpecCreateRequest(BaseModel):
    spec_name_std: str = Field(min_length=1, max_length=128)
    marketplace: str = Field(min_length=1, max_length=32)
    priority: int = Field(default=0)
    unit_product_cost: MoneyDecimal | None = None
    unit_intl_fee: MoneyDecimal | None = None
    is_active: int = Field(default=1, ge=0, le=1)
    remark: str | None = None


class SpecUpdateRequest(BaseModel):
    spec_name_std: str | None = Field(default=None, min_length=1, max_length=128)
    marketplace: str | None = Field(default=None, min_length=1, max_length=32)
    priority: int | None = None
    unit_product_cost: MoneyDecimal | None = None
    unit_intl_fee: MoneyDecimal | None = None
    is_active: int | None = Field(default=None, ge=0, le=1)
    remark: str | None = None


class SpecActivePatchRequest(BaseModel):
    is_active: int = Field(ge=0, le=1)


class SpecRuleCreateRequest(BaseModel):
    rule_type: str = Field(min_length=1, max_length=32)
    pattern_text: str = Field(min_length=1, max_length=500)
    ignore_case: int = Field(default=1, ge=0, le=1)
    priority: int = Field(default=0)
    is_active: int = Field(default=1, ge=0, le=1)
    remark: str | None = None


class SpecRuleUpdateRequest(BaseModel):
    rule_type: str | None = Field(default=None, min_length=1, max_length=32)
    pattern_text: str | None = Field(default=None, min_length=1, max_length=500)
    ignore_case: int | None = Field(default=None, ge=0, le=1)
    priority: int | None = None
    is_active: int | None = Field(default=None, ge=0, le=1)
    remark: str | None = None


class SpecRuleActivePatchRequest(BaseModel):
    is_active: int = Field(ge=0, le=1)


class SpecRulePriorityItem(BaseModel):
    rule_id: int
    priority: int


class SpecRuleReorderRequest(BaseModel):
    items: list[SpecRulePriorityItem]
