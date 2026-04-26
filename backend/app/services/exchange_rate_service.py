from datetime import date
from decimal import Decimal
from decimal import ROUND_HALF_UP
from typing import Any

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.exchange_rate import FxRateMonth

VALID_STATUS = {"ENABLED", "DISABLED"}


class ExchangeRateError(Exception):
    pass


class ExchangeRateNotFoundError(ExchangeRateError):
    pass


class ExchangeRateValidationError(ExchangeRateError):
    pass


def _normalize_currency(value: str) -> str:
    code = (value or "").strip().upper()
    if not code:
        raise ExchangeRateValidationError("currency is required")
    return code


def _normalize_period_month(value: date) -> date:
    if value.day != 1:
        raise ExchangeRateValidationError("period_month must be first day of month")
    return value


def _normalize_status(value: str) -> str:
    status = (value or "").strip().upper()
    if status not in VALID_STATUS:
        raise ExchangeRateValidationError("invalid status")
    return status


def _normalize_rate_value(value: Decimal) -> Decimal:
    if value <= 0:
        raise ExchangeRateValidationError("rate_value must be > 0")
    return value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def create_exchange_rate(db: Session, payload: dict[str, Any]) -> FxRateMonth:
    rate_month = _normalize_period_month(payload["period_month"])
    base_currency = _normalize_currency(payload["source_currency"])
    quote_currency = _normalize_currency(payload.get("target_currency", "USD"))
    if quote_currency != "USD":
        raise ExchangeRateValidationError("target_currency must be USD")
    status = _normalize_status(payload.get("status", "ENABLED"))
    rate_value = _normalize_rate_value(Decimal(str(payload["rate_value"])))

    item = FxRateMonth(
        rate_month=rate_month,
        base_currency=base_currency,
        quote_currency=quote_currency,
        rate_value=rate_value,
        status=status,
        remark=payload.get("remark"),
    )
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ExchangeRateValidationError("duplicate monthly exchange rate")
    db.refresh(item)
    return item


def list_exchange_rates(
    db: Session,
    *,
    period_month: date | None,
    source_currency: str | None,
    status: str | None,
) -> list[FxRateMonth]:
    stmt = select(FxRateMonth)
    if period_month is not None:
        stmt = stmt.where(FxRateMonth.rate_month == _normalize_period_month(period_month))
    if source_currency:
        stmt = stmt.where(FxRateMonth.base_currency == _normalize_currency(source_currency))
    if status:
        stmt = stmt.where(FxRateMonth.status == _normalize_status(status))
    stmt = stmt.order_by(FxRateMonth.rate_month.desc(), FxRateMonth.base_currency.asc(), FxRateMonth.id.desc())
    return list(db.scalars(stmt).all())


def get_exchange_rate(db: Session, rate_id: int) -> FxRateMonth:
    item = db.scalar(select(FxRateMonth).where(FxRateMonth.id == rate_id))
    if item is None:
        raise ExchangeRateNotFoundError("exchange rate not found")
    return item


def update_exchange_rate(db: Session, item: FxRateMonth, payload: dict[str, Any]) -> FxRateMonth:
    if "period_month" in payload:
        item.rate_month = _normalize_period_month(payload["period_month"])
    if "source_currency" in payload:
        item.base_currency = _normalize_currency(payload["source_currency"])
    if "target_currency" in payload:
        target_currency = _normalize_currency(payload["target_currency"])
        if target_currency != "USD":
            raise ExchangeRateValidationError("target_currency must be USD")
        item.quote_currency = target_currency
    if "rate_value" in payload and payload["rate_value"] is not None:
        item.rate_value = _normalize_rate_value(Decimal(str(payload["rate_value"])))
    if "status" in payload and payload["status"] is not None:
        item.status = _normalize_status(payload["status"])
    if "remark" in payload:
        item.remark = payload["remark"]

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ExchangeRateValidationError("duplicate monthly exchange rate")
    db.refresh(item)
    return item


def delete_exchange_rate(db: Session, rate_id: int) -> None:
    item = get_exchange_rate(db, rate_id)
    db.delete(item)
    db.commit()


def resolve_fx_rate_to_usd(db: Session, *, period_month: date, source_currency: str) -> Decimal:
    source = _normalize_currency(source_currency)
    if source == "USD":
        return Decimal("1.000000")
    item = db.scalar(
        select(FxRateMonth)
        .where(FxRateMonth.rate_month == period_month)
        .where(FxRateMonth.base_currency == source)
        .where(FxRateMonth.quote_currency == "USD")
        .where(FxRateMonth.status == "ENABLED")
    )
    if item is None:
        raise ExchangeRateValidationError("exchange rate not found for period_month/source_currency to USD")
    return Decimal(str(item.rate_value)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
