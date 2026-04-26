from datetime import date

from pydantic import BaseModel
from pydantic import Field


class ImportBatchCreateRequest(BaseModel):
    file_id: int = Field(..., ge=1)
    store_id: int = Field(..., ge=1)
    report_type: str = Field(..., min_length=1, max_length=64)
    period_month: date


class StgBulkSpecAssignRequest(BaseModel):
    row_ids: list[int] = Field(..., min_length=1)
    spec_id: int = Field(..., ge=1)
