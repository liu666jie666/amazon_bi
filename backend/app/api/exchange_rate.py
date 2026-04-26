from decimal import Decimal
from datetime import date

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.api.deps import role_required
from app.core.database import get_db
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.models.exchange_rate import FxRateMonth
from app.schemas.exchange_rate import ExchangeRateCreateRequest
from app.schemas.exchange_rate import ExchangeRateUpdateRequest
from app.services.exchange_rate_service import ExchangeRateNotFoundError
from app.services.exchange_rate_service import ExchangeRateValidationError
from app.services.exchange_rate_service import create_exchange_rate
from app.services.exchange_rate_service import delete_exchange_rate
from app.services.exchange_rate_service import get_exchange_rate
from app.services.exchange_rate_service import list_exchange_rates
from app.services.exchange_rate_service import update_exchange_rate

router = APIRouter(tags=["exchange-rate"])


def _decimal_to_str(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format(value, "f")


def _to_dict(item: FxRateMonth) -> dict:
    return {
        "id": item.id,
        "period_month": item.rate_month.isoformat() if item.rate_month else None,
        "source_currency": item.base_currency,
        "target_currency": item.quote_currency,
        "rate_value": _decimal_to_str(item.rate_value),
        "status": item.status,
        "remark": item.remark,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


@router.post("/exchange-rates", summary="Create Exchange Rate")
def create_exchange_rate_api(
    request: Request,
    payload: ExchangeRateCreateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = create_exchange_rate(db, payload.model_dump())
    except ExchangeRateValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return success_response(data=_to_dict(item), request_id=get_request_id(request))


@router.get("/exchange-rates", summary="List Exchange Rates")
def list_exchange_rates_api(
    request: Request,
    periodMonth: date | None = Query(default=None),
    sourceCurrency: str | None = Query(default=None),
    status: str | None = Query(default=None),
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = list_exchange_rates(
            db,
            period_month=periodMonth,
            source_currency=sourceCurrency,
            status=status,
        )
    except ExchangeRateValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return success_response(data=[_to_dict(item) for item in rows], request_id=get_request_id(request))


@router.get("/exchange-rates/{rate_id}", summary="Get Exchange Rate")
def get_exchange_rate_api(
    request: Request,
    rate_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = get_exchange_rate(db, rate_id)
    except ExchangeRateNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return success_response(data=_to_dict(item), request_id=get_request_id(request))


@router.put("/exchange-rates/{rate_id}", summary="Update Exchange Rate")
def update_exchange_rate_api(
    request: Request,
    rate_id: int,
    payload: ExchangeRateUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = get_exchange_rate(db, rate_id)
        updated = update_exchange_rate(db, item, payload.model_dump(exclude_unset=True))
    except ExchangeRateNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ExchangeRateValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return success_response(data=_to_dict(updated), request_id=get_request_id(request))


@router.delete("/exchange-rates/{rate_id}", summary="Delete Exchange Rate")
def delete_exchange_rate_api(
    request: Request,
    rate_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_exchange_rate(db, rate_id)
    except ExchangeRateNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return success_response(data={"deleted": True}, request_id=get_request_id(request))
