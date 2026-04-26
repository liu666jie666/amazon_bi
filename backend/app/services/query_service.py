from __future__ import annotations

from datetime import date
from decimal import Decimal
from decimal import ROUND_HALF_UP
from typing import Any

from sqlalchemy import asc
from sqlalchemy import desc
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import SysUser
from app.models.fact import FactProductMonth
from app.models.fact import FactStoreMonth
from app.models.import_job import ImportBatch
from app.models.store import Store
from app.models.store import StoreUser


class QueryError(Exception):
    pass


class QueryValidationError(QueryError):
    pass


class QueryForbiddenError(QueryError):
    pass


def _to_decimal(value: Any) -> Decimal:
    if value is None:
        return Decimal("0")
    return Decimal(str(value))


def _q3(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _q6(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _safe_div(numerator: Decimal, denominator: Decimal, scale: str = "0.000001") -> Decimal | None:
    if denominator == Decimal("0"):
        return None
    return (numerator / denominator).quantize(Decimal(scale), rounding=ROUND_HALF_UP)


def _num(value: Any) -> str | None:
    if value is None:
        return None
    return format(value, "f")


def _validate_period_range(period_start: date | None, period_end: date | None) -> None:
    if period_start and period_end and period_start > period_end:
        raise QueryValidationError("periodStart must be <= periodEnd")


def _accessible_store_ids(db: Session, user_id: int, roles: list[str]) -> set[int] | None:
    if "ADMIN" in roles:
        return None
    ids = db.scalars(
        select(StoreUser.store_id)
        .where(StoreUser.user_id == user_id)
        .where(StoreUser.status == "ENABLED")
    ).all()
    return set(ids)


def _normalize_store_filter(
    allowed_store_ids: set[int] | None,
    store_id: int | None,
) -> set[int] | None:
    if allowed_store_ids is None:
        if store_id is not None:
            return {store_id}
        return None
    if store_id is not None:
        if store_id not in allowed_store_ids:
            raise QueryForbiddenError("forbidden")
        return {store_id}
    return allowed_store_ids


def _apply_store_scope(stmt, model, scoped_store_ids: set[int] | None):
    if scoped_store_ids is None:
        return stmt
    if len(scoped_store_ids) == 0:
        return stmt.where(model.store_id == -1)
    return stmt.where(model.store_id.in_(scoped_store_ids))


def _apply_period_scope(stmt, model, period_start: date | None, period_end: date | None):
    if period_start is not None:
        stmt = stmt.where(model.period_month >= period_start)
    if period_end is not None:
        stmt = stmt.where(model.period_month <= period_end)
    return stmt


def _summary_from_records(records: list[Any]) -> dict[str, str | None]:
    gmv = Decimal("0")
    payment = Decimal("0")
    total_cost = Decimal("0")
    gross_profit = Decimal("0")
    estimated_gross_profit = Decimal("0")
    sales_num = Decimal("0")
    inventory = Decimal("0")
    inventory_disposal = Decimal("0")
    marketing_fee = Decimal("0")
    sales_refund = Decimal("0")

    for item in records:
        gmv += _to_decimal(getattr(item, "gmv", 0))
        payment += _to_decimal(getattr(item, "payment", 0))
        total_cost += _to_decimal(getattr(item, "total_cost", 0))
        gross_profit += _to_decimal(getattr(item, "gross_profit", 0))
        estimated_gross_profit += _to_decimal(getattr(item, "estimated_gross_profit", 0))
        sales_num += _to_decimal(getattr(item, "sales_num", 0))
        inventory += _to_decimal(getattr(item, "inventory", 0))
        inventory_disposal += _to_decimal(getattr(item, "inventory_disposal", 0))
        marketing_fee += _to_decimal(getattr(item, "marketing_fee", 0))
        sales_refund += _to_decimal(getattr(item, "sales_refund", 0))

    payment_rate = _safe_div(payment, gmv, "0.000001")
    profit_rate = _safe_div(estimated_gross_profit, gmv, "0.000001")
    refund_rate = _safe_div(sales_refund, sales_num, "0.000001")
    marketing_rate = _safe_div(marketing_fee, gmv, "0.000001")
    avg_order_price = _safe_div(gmv, sales_num, "0.001")
    inventory_gmv_ratio = _safe_div(gmv, inventory, "0.000001")
    turnover_months = _safe_div(inventory, sales_num, "0.000001")
    disposal_inventory_rate = _safe_div(inventory_disposal, inventory, "0.000001")

    return {
        "gmv": _num(_q3(gmv)),
        "payment": _num(_q3(payment)),
        "sales_num": _num(_q3(sales_num)),
        "inventory": _num(_q3(inventory)),
        "total_cost": _num(_q3(total_cost)),
        "gross_profit": _num(_q3(gross_profit)),
        "estimated_gross_profit": _num(_q3(estimated_gross_profit)),
        "payment_rate": _num(_q6(payment_rate)) if payment_rate is not None else None,
        "profit_rate": _num(_q6(profit_rate)) if profit_rate is not None else None,
        "refund_rate": _num(_q6(refund_rate)) if refund_rate is not None else None,
        "marketing_rate": _num(_q6(marketing_rate)) if marketing_rate is not None else None,
        "avg_order_price": _num(_q3(avg_order_price)) if avg_order_price is not None else None,
        "inventory_gmv_ratio": _num(_q6(inventory_gmv_ratio)) if inventory_gmv_ratio is not None else None,
        "turnover_months": _num(_q6(turnover_months)) if turnover_months is not None else None,
        "disposal_inventory_rate": _num(_q6(disposal_inventory_rate)) if disposal_inventory_rate is not None else None,
        "rows": str(len(records)),
    }


def list_product_performance(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
    asin: str | None,
    sku: str | None,
    keyword: str | None,
    sort_by: str | None,
    sort_order: str | None,
    include_inactive: bool,
) -> tuple[list[FactProductMonth], int]:
    _validate_period_range(period_start, period_end)
    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)

    stmt = select(FactProductMonth).where(FactProductMonth.is_deleted == 0)
    count_stmt = select(func.count(FactProductMonth.id)).where(FactProductMonth.is_deleted == 0)

    if not include_inactive:
        stmt = stmt.where(FactProductMonth.is_active == 1)
        count_stmt = count_stmt.where(FactProductMonth.is_active == 1)

    stmt = _apply_store_scope(stmt, FactProductMonth, scoped_store_ids)
    count_stmt = _apply_store_scope(count_stmt, FactProductMonth, scoped_store_ids)
    stmt = _apply_period_scope(stmt, FactProductMonth, period_start, period_end)
    count_stmt = _apply_period_scope(count_stmt, FactProductMonth, period_start, period_end)

    if asin:
        like_value = f"%{asin.strip()}%"
        stmt = stmt.where(FactProductMonth.asin.like(like_value))
        count_stmt = count_stmt.where(FactProductMonth.asin.like(like_value))
    if sku:
        like_value = f"%{sku.strip()}%"
        stmt = stmt.where(FactProductMonth.sku.like(like_value))
        count_stmt = count_stmt.where(FactProductMonth.sku.like(like_value))
    if keyword:
        like_value = f"%{keyword.strip()}%"
        stmt = stmt.where(
            (FactProductMonth.asin.like(like_value))
            | (FactProductMonth.sku.like(like_value))
            | (FactProductMonth.title.like(like_value))
        )
        count_stmt = count_stmt.where(
            (FactProductMonth.asin.like(like_value))
            | (FactProductMonth.sku.like(like_value))
            | (FactProductMonth.title.like(like_value))
        )

    sortable_fields = {
        "id", "batch_id", "store_id", "period_month", "asin", "sku", "title",
        "gmv", "payment", "total_cost", "gross_profit", "estimated_gross_profit",
        "payment_rate", "profit_rate", "refund_rate", "marketing_rate",
        "avg_order_price", "inventory_gmv_ratio", "turnover_months", "disposal_inventory_rate",
    }
    final_sort_by = sort_by if sort_by in sortable_fields else "id"
    final_sort_order = str(sort_order or "desc").lower()
    sort_col = getattr(FactProductMonth, final_sort_by)
    order_expr = desc(sort_col) if final_sort_order == "desc" else asc(sort_col)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(order_expr)
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def list_store_performance(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
    keyword: str | None,
    sort_by: str | None,
    sort_order: str | None,
    include_inactive: bool,
) -> tuple[list[FactStoreMonth], int]:
    _validate_period_range(period_start, period_end)
    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)

    stmt = select(FactStoreMonth).where(FactStoreMonth.is_deleted == 0)
    count_stmt = select(func.count(FactStoreMonth.id)).where(FactStoreMonth.is_deleted == 0)

    if not include_inactive:
        stmt = stmt.where(FactStoreMonth.is_active == 1)
        count_stmt = count_stmt.where(FactStoreMonth.is_active == 1)

    stmt = _apply_store_scope(stmt, FactStoreMonth, scoped_store_ids)
    count_stmt = _apply_store_scope(count_stmt, FactStoreMonth, scoped_store_ids)
    stmt = _apply_period_scope(stmt, FactStoreMonth, period_start, period_end)
    count_stmt = _apply_period_scope(count_stmt, FactStoreMonth, period_start, period_end)

    if keyword:
        like_value = f"%{keyword.strip()}%"
        matched_ids = set(
            db.scalars(
                select(Store.id).where(
                    (Store.store_name.like(like_value)) | (Store.store_code.like(like_value))
                )
            ).all()
        )
        if scoped_store_ids is not None:
            matched_ids = matched_ids & scoped_store_ids
        if not matched_ids:
            stmt = stmt.where(FactStoreMonth.store_id == -1)
            count_stmt = count_stmt.where(FactStoreMonth.store_id == -1)
        else:
            stmt = stmt.where(FactStoreMonth.store_id.in_(matched_ids))
            count_stmt = count_stmt.where(FactStoreMonth.store_id.in_(matched_ids))

    sortable_fields = {
        "id", "batch_id", "store_id", "period_month", "gmv", "payment", "total_cost",
        "gross_profit", "estimated_gross_profit", "payment_rate", "profit_rate",
        "refund_rate", "marketing_rate", "avg_order_price", "inventory_gmv_ratio",
        "turnover_months", "disposal_inventory_rate",
    }
    final_sort_by = sort_by if sort_by in sortable_fields else "id"
    final_sort_order = str(sort_order or "desc").lower()
    sort_col = getattr(FactStoreMonth, final_sort_by)
    order_expr = desc(sort_col) if final_sort_order == "desc" else asc(sort_col)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(order_expr)
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def _list_product_records_for_analysis(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
    asin: str | None = None,
) -> list[FactProductMonth]:
    _validate_period_range(period_start, period_end)
    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)

    stmt = (
        select(FactProductMonth)
        .where(FactProductMonth.is_deleted == 0)
        .where(FactProductMonth.is_active == 1)
    )
    stmt = _apply_store_scope(stmt, FactProductMonth, scoped_store_ids)
    stmt = _apply_period_scope(stmt, FactProductMonth, period_start, period_end)
    if asin:
        like_value = f"%{asin.strip().lower()}%"
        stmt = stmt.where(func.lower(FactProductMonth.asin).like(like_value))
    return list(db.scalars(stmt.order_by(FactProductMonth.period_month.asc(), FactProductMonth.id.asc())).all())


def _list_store_records_for_analysis(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> list[FactStoreMonth]:
    _validate_period_range(period_start, period_end)
    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)

    stmt = (
        select(FactStoreMonth)
        .where(FactStoreMonth.is_deleted == 0)
        .where(FactStoreMonth.is_active == 1)
    )
    stmt = _apply_store_scope(stmt, FactStoreMonth, scoped_store_ids)
    stmt = _apply_period_scope(stmt, FactStoreMonth, period_start, period_end)
    return list(db.scalars(stmt.order_by(FactStoreMonth.period_month.asc(), FactStoreMonth.id.asc())).all())


def get_product_profit_summary(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> dict[str, str | None]:
    rows = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    return _summary_from_records(rows)


def get_store_profit_summary(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> dict[str, str | None]:
    store_rows = _list_store_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    # FactStoreMonth does not carry raw marketing_fee/sales_refund numerators.
    # Use store-level totals for denominator and product-level sums for numerators.
    gmv = Decimal("0")
    sales_num = Decimal("0")
    for item in store_rows:
        gmv += _to_decimal(item.gmv)
        sales_num += _to_decimal(item.sales_num)

    product_rows = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    marketing_fee = Decimal("0")
    sales_refund = Decimal("0")
    for item in product_rows:
        marketing_fee += _to_decimal(item.marketing_fee)
        sales_refund += _to_decimal(item.sales_refund)

    summary = _summary_from_records(store_rows)
    refund_rate = _safe_div(sales_refund, sales_num, "0.000001")
    marketing_rate = _safe_div(marketing_fee, gmv, "0.000001")
    summary["refund_rate"] = _num(_q6(refund_rate)) if refund_rate is not None else None
    summary["marketing_rate"] = _num(_q6(marketing_rate)) if marketing_rate is not None else None
    return summary


def get_product_profit_trends(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> list[dict[str, str | None]]:
    rows = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    grouped: dict[date, dict[str, Decimal]] = {}
    for item in rows:
        key = item.period_month
        if key not in grouped:
            grouped[key] = {"gmv": Decimal("0"), "payment": Decimal("0"), "total_cost": Decimal("0"), "estimated_gross_profit": Decimal("0")}
        grouped[key]["gmv"] += _to_decimal(item.gmv)
        grouped[key]["payment"] += _to_decimal(item.payment)
        grouped[key]["total_cost"] += _to_decimal(item.total_cost)
        grouped[key]["estimated_gross_profit"] += _to_decimal(item.estimated_gross_profit)

    result: list[dict[str, str | None]] = []
    for month in sorted(grouped.keys()):
        g = grouped[month]
        rate = _safe_div(g["estimated_gross_profit"], g["gmv"], "0.000001")
        result.append(
            {
                "period_month": month.isoformat(),
                "gmv": _num(_q3(g["gmv"])),
                "payment": _num(_q3(g["payment"])),
                "total_cost": _num(_q3(g["total_cost"])),
                "estimated_gross_profit": _num(_q3(g["estimated_gross_profit"])),
                "profit_rate": _num(_q6(rate)) if rate is not None else None,
            }
        )
    return result


def get_store_profit_trends(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> list[dict[str, str | None]]:
    rows = _list_store_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    grouped: dict[date, dict[str, Decimal]] = {}
    for item in rows:
        key = item.period_month
        if key not in grouped:
            grouped[key] = {"gmv": Decimal("0"), "payment": Decimal("0"), "total_cost": Decimal("0"), "estimated_gross_profit": Decimal("0")}
        grouped[key]["gmv"] += _to_decimal(item.gmv)
        grouped[key]["payment"] += _to_decimal(item.payment)
        grouped[key]["total_cost"] += _to_decimal(item.total_cost)
        grouped[key]["estimated_gross_profit"] += _to_decimal(item.estimated_gross_profit)

    result: list[dict[str, str | None]] = []
    for month in sorted(grouped.keys()):
        g = grouped[month]
        rate = _safe_div(g["estimated_gross_profit"], g["gmv"], "0.000001")
        result.append(
            {
                "period_month": month.isoformat(),
                "gmv": _num(_q3(g["gmv"])),
                "payment": _num(_q3(g["payment"])),
                "total_cost": _num(_q3(g["total_cost"])),
                "estimated_gross_profit": _num(_q3(g["estimated_gross_profit"])),
                "profit_rate": _num(_q6(rate)) if rate is not None else None,
            }
        )
    return result


def get_product_profit_pies(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> list[dict[str, str]]:
    rows = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    grouped: dict[int, Decimal] = {}
    for item in rows:
        grouped[item.store_id] = grouped.get(item.store_id, Decimal("0")) + _to_decimal(item.estimated_gross_profit)

    store_ids = list(grouped.keys())
    store_map: dict[int, str] = {}
    if store_ids:
        stores = db.scalars(select(Store).where(Store.id.in_(store_ids))).all()
        store_map = {item.id: item.store_name for item in stores}

    result = [
        {
            "store_id": str(store_id_item),
            "store_name": store_map.get(store_id_item, str(store_id_item)),
            "estimated_gross_profit": _num(_q3(amount)) or "0.000",
        }
        for store_id_item, amount in sorted(grouped.items(), key=lambda item: item[1], reverse=True)
    ]
    return result


def get_store_profit_pies(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
) -> list[dict[str, str]]:
    rows = _list_store_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    grouped: dict[int, Decimal] = {}
    for item in rows:
        grouped[item.store_id] = grouped.get(item.store_id, Decimal("0")) + _to_decimal(item.estimated_gross_profit)

    store_ids = list(grouped.keys())
    store_map: dict[int, str] = {}
    if store_ids:
        stores = db.scalars(select(Store).where(Store.id.in_(store_ids))).all()
        store_map = {item.id: item.store_name for item in stores}

    result = [
        {
            "store_id": str(store_id_item),
            "store_name": store_map.get(store_id_item, str(store_id_item)),
            "estimated_gross_profit": _num(_q3(amount)) or "0.000",
        }
        for store_id_item, amount in sorted(grouped.items(), key=lambda item: item[1], reverse=True)
    ]
    return result


def get_product_profit_bars(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
    limit: int,
) -> list[dict[str, str]]:
    rows = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    grouped: dict[tuple[str, str], Decimal] = {}
    for item in rows:
        key = (item.asin, item.sku)
        grouped[key] = grouped.get(key, Decimal("0")) + _to_decimal(item.estimated_gross_profit)

    ranked = sorted(grouped.items(), key=lambda item: item[1], reverse=True)[:limit]
    return [
        {
            "asin": key[0],
            "sku": key[1],
            "estimated_gross_profit": _num(_q3(value)) or "0.000",
        }
        for key, value in ranked
    ]


def get_store_profit_bars(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
    limit: int,
) -> list[dict[str, str]]:
    rows = _list_store_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    grouped: dict[int, Decimal] = {}
    for item in rows:
        grouped[item.store_id] = grouped.get(item.store_id, Decimal("0")) + _to_decimal(item.estimated_gross_profit)

    store_ids = list(grouped.keys())
    store_map: dict[int, str] = {}
    if store_ids:
        stores = db.scalars(select(Store).where(Store.id.in_(store_ids))).all()
        store_map = {item.id: item.store_name for item in stores}

    ranked = sorted(grouped.items(), key=lambda item: item[1], reverse=True)[:limit]
    return [
        {
            "store_id": str(store_id_item),
            "store_name": store_map.get(store_id_item, str(store_id_item)),
            "estimated_gross_profit": _num(_q3(value)) or "0.000",
        }
        for store_id_item, value in ranked
    ]


def search_asin(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    keyword: str,
    store_id: int | None,
    limit: int,
) -> list[dict[str, str]]:
    text = (keyword or "").strip()
    if not text:
        raise QueryValidationError("keyword is required")
    if limit <= 0 or limit > 100:
        raise QueryValidationError("limit must be between 1 and 100")

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)

    stmt = (
        select(FactProductMonth.asin, func.max(FactProductMonth.period_month))
        .where(FactProductMonth.is_deleted == 0)
        .where(FactProductMonth.is_active == 1)
        .where(FactProductMonth.asin.like(f"%{text}%"))
    )
    stmt = _apply_store_scope(stmt, FactProductMonth, scoped_store_ids)
    stmt = stmt.group_by(FactProductMonth.asin).order_by(func.max(FactProductMonth.period_month).desc()).limit(limit)

    rows = db.execute(stmt).all()
    return [{"asin": item[0], "latest_period_month": item[1].isoformat() if item[1] else None} for item in rows]


def asin_diagnosis(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    asin: str,
    store_id: int | None,
    sku: str | None,
    keyword: str | None,
    period_start: date | None,
    period_end: date | None,
) -> dict[str, Any]:
    asin_text = (asin or "").strip()
    if not asin_text:
        raise QueryValidationError("asin is required")

    rows = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
        asin=asin_text,
    )
    sku_text = (sku or "").strip()
    if sku_text:
        rows = [item for item in rows if sku_text.lower() in (item.sku or "").lower()]
    keyword_text = (keyword or "").strip()
    if keyword_text:
        lower_text = keyword_text.lower()
        rows = [
            item for item in rows
            if lower_text in (item.asin or "").lower()
            or lower_text in (item.sku or "").lower()
            or lower_text in (item.title or "").lower()
        ]
    summary = _summary_from_records(rows)

    trend_map: dict[date, dict[str, Decimal]] = {}
    store_map: dict[int, dict[str, Decimal]] = {}
    asin_group: dict[str, dict[str, Decimal | str | int | None]] = {}

    gmv_total = Decimal("0")
    payment_total = Decimal("0")
    gross_profit_total = Decimal("0")
    sales_num_total = Decimal("0")
    inventory_total = Decimal("0")
    inventory_clearance_total = Decimal("0")
    inventory_disposal_total = Decimal("0")
    inventory_remove_total = Decimal("0")
    marketing_fee_total = Decimal("0")
    ad_fee_total = Decimal("0")
    sponsored_prod_charged_qty_total = Decimal("0")
    aged_inv_charged_qty_total = Decimal("0")
    aged_inv_surcharge_total = Decimal("0")
    storage_util_charged_qty_total = Decimal("0")
    storage_util_surcharge_total = Decimal("0")
    fba_fee_total = Decimal("0")
    amz_fee_total = Decimal("0")
    sales_refund_total = Decimal("0")
    spec_count: dict[int, int] = {}
    month_set: set[date] = set()

    for item in rows:
        trend_key = item.period_month
        month_set.add(trend_key)
        if trend_key not in trend_map:
            trend_map[trend_key] = {"gmv": Decimal("0"), "estimated_gross_profit": Decimal("0")}
        trend_map[trend_key]["gmv"] += _to_decimal(item.gmv)
        trend_map[trend_key]["estimated_gross_profit"] += _to_decimal(item.estimated_gross_profit)

        if item.store_id not in store_map:
            store_map[item.store_id] = {"gmv": Decimal("0"), "estimated_gross_profit": Decimal("0")}
        store_map[item.store_id]["gmv"] += _to_decimal(item.gmv)
        store_map[item.store_id]["estimated_gross_profit"] += _to_decimal(item.estimated_gross_profit)

        asin_key = item.asin or "-"
        if asin_key not in asin_group:
            asin_group[asin_key] = {
                "asin": item.asin or "",
                "sku": item.sku or "",
                "gmv": Decimal("0"),
                "estimated_gross_profit": Decimal("0"),
            }
        asin_group[asin_key]["gmv"] = _to_decimal(asin_group[asin_key]["gmv"]) + _to_decimal(item.gmv)
        asin_group[asin_key]["estimated_gross_profit"] = _to_decimal(asin_group[asin_key]["estimated_gross_profit"]) + _to_decimal(
            item.estimated_gross_profit
        )

        gmv_total += _to_decimal(item.gmv)
        payment_total += _to_decimal(item.payment)
        gross_profit_total += _to_decimal(item.gross_profit)
        sales_num_total += _to_decimal(item.sales_num)
        inventory_total += _to_decimal(item.inventory)
        inventory_clearance_total += _to_decimal(item.inventory_clearance)
        inventory_disposal_total += _to_decimal(item.inventory_disposal)
        inventory_remove_total += _to_decimal(item.inventory_remove)
        marketing_fee_total += _to_decimal(item.marketing_fee)
        ad_fee_total += _to_decimal(item.ad_fee)
        sponsored_prod_charged_qty_total += _to_decimal(item.sponsored_prod_charged_qty)
        aged_inv_charged_qty_total += _to_decimal(item.aged_inv_charged_qty)
        aged_inv_surcharge_total += _to_decimal(item.aged_inv_surcharge_total)
        storage_util_charged_qty_total += _to_decimal(item.storage_util_charged_qty)
        storage_util_surcharge_total += _to_decimal(item.storage_util_surcharge_total)
        fba_fee_total += _to_decimal(item.fba_fee)
        amz_fee_total += _to_decimal(item.amz_fee)
        sales_refund_total += _to_decimal(item.sales_refund)
        if item.spec_id is not None:
            spec_count[item.spec_id] = spec_count.get(item.spec_id, 0) + 1

    store_rows = db.scalars(select(Store).where(Store.id.in_(list(store_map.keys())))).all() if store_map else []
    store_name_map = {item.id: item.store_name for item in store_rows}
    store_marketplace_map = {item.id: item.marketplace for item in store_rows}

    trends = [
        {
            "period_month": month.isoformat(),
            "gmv": _num(_q3(values["gmv"])),
            "estimated_gross_profit": _num(_q3(values["estimated_gross_profit"])),
        }
        for month, values in sorted(trend_map.items(), key=lambda item: item[0])
    ]
    store_breakdown: list[dict[str, str | None]] = []

    asin_rows: list[dict[str, str | None]] = []
    for value in asin_group.values():
        asin_gmv = _to_decimal(value["gmv"])
        asin_gp = _to_decimal(value["estimated_gross_profit"])
        asin_rows.append(
            {
                "asin": str(value["asin"]),
                "sku": str(value["sku"]),
                "gmv": _num(_q3(asin_gmv)),
                "estimated_gross_profit": _num(_q3(asin_gp)),
                "profit_rate": _num(_q6(_safe_div(asin_gp, asin_gmv))) if asin_gmv != Decimal("0") else None,
            }
        )
    contributors = sorted(asin_rows, key=lambda item: _to_decimal(item["estimated_gross_profit"]), reverse=True)[:10]
    drags = sorted(asin_rows, key=lambda item: _to_decimal(item["estimated_gross_profit"]))[:10]
    profit_sku_count = sum(1 for item in asin_rows if _to_decimal(item["estimated_gross_profit"]) > Decimal("0"))
    loss_sku_count = sum(1 for item in asin_rows if _to_decimal(item["estimated_gross_profit"]) < Decimal("0"))
    total_sku_count = len(asin_rows)
    sku_pnl = {
        "profit_sku_count": profit_sku_count,
        "loss_sku_count": loss_sku_count,
        "profit_sku_rate": _num(_q6(_safe_div(Decimal(profit_sku_count), Decimal(total_sku_count))))
        if total_sku_count > 0
        else None,
        "loss_sku_rate": _num(_q6(_safe_div(Decimal(loss_sku_count), Decimal(total_sku_count))))
        if total_sku_count > 0
        else None,
    }

    cost_platforms_total = sum((_to_decimal(item.cost_platforms) for item in rows), Decimal("0"))
    cost_component_total = marketing_fee_total + fba_fee_total + amz_fee_total + sales_refund_total
    cost_pie_base = cost_platforms_total if cost_platforms_total != Decimal("0") else cost_component_total
    cost_composition = {
        "gmv": _num(_q3(gmv_total)),
        "platform_side_cost": _num(_q3(cost_platforms_total)),
        "logistics_cost": _num(_q3(sum((_to_decimal(item.total_intl_fee) for item in rows), Decimal("0")))),
        "product_cost": _num(_q3(sum((_to_decimal(item.total_product_cost) for item in rows), Decimal("0")))),
        "remaining_profit_space": _num(_q3(sum((_to_decimal(item.estimated_gross_profit) for item in rows), Decimal("0")))),
    }
    cost_platforms_pie_rows = [
        {
            "name": "MarketingFee",
            "value": _num(_q3(marketing_fee_total)),
            "ratio": _num(_q6(_safe_div(marketing_fee_total, cost_pie_base))) if cost_pie_base != Decimal("0") else None,
        },
        {
            "name": "FbaFee",
            "value": _num(_q3(fba_fee_total)),
            "ratio": _num(_q6(_safe_div(fba_fee_total, cost_pie_base))) if cost_pie_base != Decimal("0") else None,
        },
        {
            "name": "AmzFee",
            "value": _num(_q3(amz_fee_total)),
            "ratio": _num(_q6(_safe_div(amz_fee_total, cost_pie_base))) if cost_pie_base != Decimal("0") else None,
        },
        {
            "name": "SalesRefund",
            "value": _num(_q3(sales_refund_total)),
            "ratio": _num(_q6(_safe_div(sales_refund_total, cost_pie_base))) if cost_pie_base != Decimal("0") else None,
        },
    ]

    disposal_total = inventory_clearance_total + inventory_disposal_total + inventory_remove_total
    inventory_composition_rows = [
        {
            "name": "SalesNum",
            "value": _num(_q3(sales_num_total)),
            "ratio": _num(_q6(_safe_div(sales_num_total, inventory_total))) if inventory_total != Decimal("0") else None,
        },
        {
            "name": "DisposedInventory",
            "value": _num(_q3(disposal_total)),
            "ratio": _num(_q6(_safe_div(disposal_total, inventory_total))) if inventory_total != Decimal("0") else None,
        },
    ]

    store_profit_rate = None
    store_inventory_gmv_ratio = None
    store_ad_gmv_rate = None
    store_marketing_fee_total = Decimal("0")
    store_total_gmv_map: dict[int, Decimal] = {}
    store_gmv_total = Decimal("0")
    if rows:
        store_ids = {item.store_id for item in rows}
        months = {item.period_month for item in rows}
        store_facts = list(
            db.scalars(
                select(FactStoreMonth)
                .where(FactStoreMonth.is_deleted == 0)
                .where(FactStoreMonth.is_active == 1)
                .where(FactStoreMonth.store_id.in_(store_ids))
                .where(FactStoreMonth.period_month.in_(months))
            ).all()
        )
        if store_facts:
            store_gmv_total = sum((_to_decimal(item.gmv) for item in store_facts), Decimal("0"))
            store_est_gp_total = sum((_to_decimal(item.estimated_gross_profit) for item in store_facts), Decimal("0"))
            store_inventory_total = sum((_to_decimal(item.inventory) for item in store_facts), Decimal("0"))
            for item in store_facts:
                store_total_gmv_map[item.store_id] = store_total_gmv_map.get(item.store_id, Decimal("0")) + _to_decimal(item.gmv)
            store_profit_rate = _safe_div(store_est_gp_total, store_gmv_total, "0.000001")
            store_inventory_gmv_ratio = _safe_div(store_gmv_total, store_inventory_total, "0.000001")
            store_marketing_fee_total = sum(
                (_to_decimal(item.marketing_rate) * _to_decimal(item.gmv) for item in store_facts),
                Decimal("0"),
            )

        peer_rows = list(
            db.scalars(
                select(FactProductMonth)
                .where(FactProductMonth.is_deleted == 0)
                .where(FactProductMonth.is_active == 1)
                .where(FactProductMonth.store_id.in_(store_ids))
                .where(FactProductMonth.period_month.in_(months))
            ).all()
        )
        if peer_rows:
            peer_gmv_total = sum((_to_decimal(item.gmv) for item in peer_rows), Decimal("0"))
            peer_ad_total = sum((_to_decimal(item.ad_fee) for item in peer_rows), Decimal("0"))
            if store_marketing_fee_total == Decimal("0"):
                store_marketing_fee_total = sum((_to_decimal(item.marketing_fee) for item in peer_rows), Decimal("0"))
            store_ad_gmv_rate = _safe_div(peer_ad_total, peer_gmv_total, "0.000001")

    store_breakdown = [
        {
            "store_id": str(store_id_item),
            "store_name": store_name_map.get(store_id_item, str(store_id_item)),
            "asin_gmv": _num(_q3(values["gmv"])),
            "store_gmv": _num(_q3(store_total_gmv_map.get(store_id_item, Decimal("0")))),
            "contribution_rate": _num(
                _q6(_safe_div(values["gmv"], store_total_gmv_map.get(store_id_item, Decimal("0"))))
            ) if store_total_gmv_map.get(store_id_item, Decimal("0")) != Decimal("0") else None,
            "estimated_gross_profit": _num(_q3(values["estimated_gross_profit"])),
        }
        for store_id_item, values in sorted(store_map.items(), key=lambda item: item[1]["gmv"], reverse=True)
    ]

    diagnosis_tips: list[str] = []
    payment_rate = _safe_div(payment_total, gmv_total, "0.000001")
    if payment_rate is not None and payment_rate < Decimal("0.4"):
        diagnosis_tips.append("回款率过低")
    if disposal_total > Decimal("10"):
        diagnosis_tips.append("弃置库存过多")
    turnover_months = _safe_div(inventory_total, sales_num_total, "0.000001")
    if turnover_months is not None and turnover_months > Decimal("5") and inventory_total > Decimal("10"):
        diagnosis_tips.append("库存过多")
    if sales_num_total < Decimal("5"):
        diagnosis_tips.append("滞销风险")
    if gross_profit_total < Decimal("0"):
        diagnosis_tips.append("产品亏损")
    if marketing_fee_total > store_marketing_fee_total and store_marketing_fee_total > Decimal("0"):
        diagnosis_tips.append("产品月度营销费偏高")
    product_profit_rate = _safe_div(sum((_to_decimal(item.estimated_gross_profit) for item in rows), Decimal("0")), gmv_total, "0.000001")
    if product_profit_rate is not None and store_profit_rate is not None and product_profit_rate < store_profit_rate:
        diagnosis_tips.append("低利润率")
    product_inventory_gmv_ratio = _safe_div(gmv_total, inventory_total, "0.000001")
    if (
        product_inventory_gmv_ratio is not None
        and store_inventory_gmv_ratio is not None
        and product_inventory_gmv_ratio < store_inventory_gmv_ratio
    ):
        diagnosis_tips.append("库存贡献低")
    product_ad_gmv_rate = _safe_div(ad_fee_total, gmv_total, "0.000001")
    if product_ad_gmv_rate is not None and store_ad_gmv_rate is not None and product_ad_gmv_rate < store_ad_gmv_rate:
        diagnosis_tips.append("广告费占比高")
    if storage_util_charged_qty_total > Decimal("0") or storage_util_surcharge_total > Decimal("0"):
        diagnosis_tips.append(
            f"仓库利用率低，低效库存：{_num(_q3(storage_util_charged_qty_total))} 个，费用 {_num(_q3(storage_util_surcharge_total))}"
        )
    if aged_inv_charged_qty_total > Decimal("0") or aged_inv_surcharge_total > Decimal("0"):
        diagnosis_tips.append(
            f"存在超龄库存，超龄库存：{_num(_q3(aged_inv_charged_qty_total))} 件，费用 {_num(_q3(aged_inv_surcharge_total))}"
        )
    if sales_num_total < sponsored_prod_charged_qty_total:
        diagnosis_tips.append(
            f"广告异常，广告点击：{_num(_q3(sponsored_prod_charged_qty_total))}，总销量：{_num(_q3(sales_num_total))}"
        )

    major_items: list[dict[str, str | None]] = []
    if payment_rate is not None and payment_rate < Decimal("0.4"):
        major_items.append({"item": "回款率过低", "value": _num(_q6(payment_rate))})
    if disposal_total > Decimal("10"):
        major_items.append({"item": "弃置库存过多", "value": _num(_q3(disposal_total))})
    if turnover_months is not None and turnover_months > Decimal("5") and inventory_total > Decimal("10"):
        major_items.append({"item": "库存过多", "value": _num(_q3(inventory_total))})
    if sales_num_total < Decimal("5"):
        major_items.append({"item": "滞销风险", "value": _num(_q3(sales_num_total))})
    if gross_profit_total < Decimal("0"):
        major_items.append({"item": "产品亏损", "value": _num(_q3(gross_profit_total))})
    if store_marketing_fee_total > Decimal("0") and store_gmv_total > Decimal("0"):
        expected_marketing = (gmv_total / store_gmv_total).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP) * store_marketing_fee_total
        if marketing_fee_total > expected_marketing:
            major_items.append(
                {
                    "item": "营销费用过高",
                    "value": f"{_num(_q3(marketing_fee_total))} / {_num(_q3(expected_marketing))}",
                }
            )
    if product_profit_rate is not None and store_profit_rate is not None and product_profit_rate < store_profit_rate:
        major_items.append({"item": "低利润率", "value": _num(_q6(product_profit_rate))})
    if (
        product_inventory_gmv_ratio is not None
        and store_inventory_gmv_ratio is not None
        and product_inventory_gmv_ratio < store_inventory_gmv_ratio
    ):
        major_items.append({"item": "库存贡献低", "value": _num(_q6(product_inventory_gmv_ratio))})
    if product_ad_gmv_rate is not None and store_ad_gmv_rate is not None and product_ad_gmv_rate < store_ad_gmv_rate:
        major_items.append({"item": "广告费占比高", "value": _num(_q6(product_ad_gmv_rate))})
    if storage_util_charged_qty_total > Decimal("0") or storage_util_surcharge_total > Decimal("0"):
        major_items.append(
            {
                "item": "仓库利用率低",
                "value": f"低效库存 {_num(_q3(storage_util_charged_qty_total))}，费用 {_num(_q3(storage_util_surcharge_total))}",
            }
        )
    if aged_inv_charged_qty_total > Decimal("0") or aged_inv_surcharge_total > Decimal("0"):
        major_items.append(
            {
                "item": "存在超龄库存",
                "value": f"超龄库存 {_num(_q3(aged_inv_charged_qty_total))}，费用 {_num(_q3(aged_inv_surcharge_total))}",
            }
        )
    if sales_num_total < sponsored_prod_charged_qty_total:
        major_items.append(
            {
                "item": "广告异常",
                "value": f"广告点击 {_num(_q3(sponsored_prod_charged_qty_total))}，总销量 {_num(_q3(sales_num_total))}",
            }
        )
    # Market-level same month + same spec benchmark bars
    target_spec_id = None
    if spec_count:
        target_spec_id = sorted(spec_count.items(), key=lambda item: item[1], reverse=True)[0][0]
    target_month = period_start if (period_start is not None and period_end == period_start) else (max(month_set) if month_set else None)
    target_marketplace = None
    if store_id is not None:
        target_marketplace = store_marketplace_map.get(store_id)
    if target_marketplace is None and rows:
        target_marketplace = store_marketplace_map.get(rows[0].store_id)

    avg_order_price_market = {"marketplace": target_marketplace, "period_month": target_month.isoformat() if target_month else None, "spec_id": target_spec_id, "rows": [], "avg_line": None}
    avg_payment_per_sales_market = {"marketplace": target_marketplace, "period_month": target_month.isoformat() if target_month else None, "spec_id": target_spec_id, "rows": [], "avg_line": None}
    avg_inventory_gmv_ratio_market = {"marketplace": target_marketplace, "period_month": target_month.isoformat() if target_month else None, "spec_id": target_spec_id, "rows": [], "avg_line": None}
    avg_ad_gmv_rate_market = {"marketplace": target_marketplace, "period_month": target_month.isoformat() if target_month else None, "spec_id": target_spec_id, "rows": [], "avg_line": None}
    if target_month and target_spec_id and target_marketplace:
        market_rows = db.execute(
            select(FactProductMonth, Store)
            .join(Store, Store.id == FactProductMonth.store_id)
            .where(FactProductMonth.is_deleted == 0)
            .where(FactProductMonth.is_active == 1)
            .where(FactProductMonth.period_month == target_month)
            .where(FactProductMonth.spec_id == target_spec_id)
            .where(Store.marketplace == target_marketplace)
        ).all()
        grouped_market: dict[int, dict[str, Decimal | str]] = {}
        for fact_item, store_item in market_rows:
            sid = fact_item.store_id
            if sid not in grouped_market:
                grouped_market[sid] = {
                    "store_name": store_item.store_name,
                    "gmv": Decimal("0"),
                    "payment": Decimal("0"),
                    "sales_num": Decimal("0"),
                    "inventory": Decimal("0"),
                    "ad_fee": Decimal("0"),
                }
            grouped_market[sid]["gmv"] += _to_decimal(fact_item.gmv)
            grouped_market[sid]["payment"] += _to_decimal(fact_item.payment)
            grouped_market[sid]["sales_num"] += _to_decimal(fact_item.sales_num)
            grouped_market[sid]["inventory"] += _to_decimal(fact_item.inventory)
            grouped_market[sid]["ad_fee"] += _to_decimal(fact_item.ad_fee)

        avg_order_values: list[Decimal] = []
        avg_payment_values: list[Decimal] = []
        avg_inventory_gmv_ratio_values: list[Decimal] = []
        avg_ad_gmv_rate_values: list[Decimal] = []
        for sid, value in grouped_market.items():
            store_sales_num = _to_decimal(value["sales_num"])
            store_avg_order = _safe_div(_to_decimal(value["gmv"]), store_sales_num, "0.001")
            store_avg_payment = _safe_div(_to_decimal(value["payment"]), store_sales_num, "0.001")
            store_inventory_gmv_ratio = _safe_div(_to_decimal(value["gmv"]), _to_decimal(value["inventory"]), "0.000001")
            store_ad_gmv_rate = _safe_div(_to_decimal(value["ad_fee"]), _to_decimal(value["gmv"]), "0.000001")
            if store_avg_order is not None:
                avg_order_values.append(store_avg_order)
            if store_avg_payment is not None:
                avg_payment_values.append(store_avg_payment)
            if store_inventory_gmv_ratio is not None:
                avg_inventory_gmv_ratio_values.append(store_inventory_gmv_ratio)
            if store_ad_gmv_rate is not None:
                avg_ad_gmv_rate_values.append(store_ad_gmv_rate)
            avg_order_price_market["rows"].append(
                {
                    "store_id": str(sid),
                    "store_name": str(value["store_name"]),
                    "value": _num(_q3(store_avg_order)) if store_avg_order is not None else None,
                }
            )
            avg_payment_per_sales_market["rows"].append(
                {
                    "store_id": str(sid),
                    "store_name": str(value["store_name"]),
                    "value": _num(_q3(store_avg_payment)) if store_avg_payment is not None else None,
                }
            )
            avg_inventory_gmv_ratio_market["rows"].append(
                {
                    "store_id": str(sid),
                    "store_name": str(value["store_name"]),
                    "value": _num(_q6(store_inventory_gmv_ratio)) if store_inventory_gmv_ratio is not None else None,
                }
            )
            avg_ad_gmv_rate_market["rows"].append(
                {
                    "store_id": str(sid),
                    "store_name": str(value["store_name"]),
                    "value": _num(_q6(store_ad_gmv_rate)) if store_ad_gmv_rate is not None else None,
                }
            )
        if avg_order_values:
            avg_order_price_market["avg_line"] = _num(_q3(sum(avg_order_values, Decimal("0")) / Decimal(len(avg_order_values))))
        if avg_payment_values:
            avg_payment_per_sales_market["avg_line"] = _num(_q3(sum(avg_payment_values, Decimal("0")) / Decimal(len(avg_payment_values))))
        if avg_inventory_gmv_ratio_values:
            avg_inventory_gmv_ratio_market["avg_line"] = _num(
                _q6(sum(avg_inventory_gmv_ratio_values, Decimal("0")) / Decimal(len(avg_inventory_gmv_ratio_values)))
            )
        if avg_ad_gmv_rate_values:
            avg_ad_gmv_rate_market["avg_line"] = _num(
                _q6(sum(avg_ad_gmv_rate_values, Decimal("0")) / Decimal(len(avg_ad_gmv_rate_values)))
            )

    return {
        "asin": asin_text,
        "summary": summary,
        "trends": trends,
        "stores": store_breakdown,
        "sku_pnl": sku_pnl,
        "top_contributors": contributors,
        "top_drags": drags,
        "cost_composition": cost_composition,
        "cost_platforms_pie": {
            "total": _num(_q3(cost_pie_base)),
            "rows": cost_platforms_pie_rows,
        },
        "inventory_composition_pie": {
            "total": _num(_q3(inventory_total)),
            "rows": inventory_composition_rows,
        },
        "diagnosis_tips": diagnosis_tips,
        "major_items": major_items,
        "avg_order_price_market": avg_order_price_market,
        "avg_payment_per_sales_market": avg_payment_per_sales_market,
        "avg_inventory_gmv_ratio_market": avg_inventory_gmv_ratio_market,
        "avg_ad_gmv_rate_market": avg_ad_gmv_rate_market,
    }


def store_diagnosis(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int,
    keyword: str | None,
    period_start: date | None,
    period_end: date | None,
    top_n: int,
) -> dict[str, Any]:
    if top_n <= 0 or top_n > 100:
        raise QueryValidationError("topN must be between 1 and 100")

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)
    if scoped_store_ids is not None and store_id not in scoped_store_ids:
        raise QueryForbiddenError("forbidden")

    store_row = db.scalar(select(Store).where(Store.id == store_id))
    if store_row is None:
        raise QueryValidationError("store not found")

    store_records = _list_store_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )
    summary = _summary_from_records(store_records)

    product_records = _list_product_records_for_analysis(
        db,
        user_id=user_id,
        roles=roles,
        store_id=store_id,
        period_start=period_start,
        period_end=period_end,
    )

    asin_group: dict[str, dict[str, Decimal | str]] = {}
    for item in product_records:
        asin_key = item.asin or "-"
        if asin_key not in asin_group:
            asin_group[asin_key] = {
                "asin": item.asin or "",
                "sku": item.sku or "",
                "gmv": Decimal("0"),
                "estimated_gross_profit": Decimal("0"),
                "inventory": Decimal("0"),
                "sales_num": Decimal("0"),
                "inventory_clearance": Decimal("0"),
                "inventory_disposal": Decimal("0"),
                "inventory_remove": Decimal("0"),
                "aged_inv_charged_qty": Decimal("0"),
                "aged_inv_surcharge_total": Decimal("0"),
                "storage_util_charged_qty": Decimal("0"),
                "storage_util_surcharge_total": Decimal("0"),
                "sponsored_prod_charged_qty": Decimal("0"),
            }
        asin_group[asin_key]["gmv"] = _to_decimal(asin_group[asin_key]["gmv"]) + _to_decimal(item.gmv)
        asin_group[asin_key]["estimated_gross_profit"] = _to_decimal(asin_group[asin_key]["estimated_gross_profit"]) + _to_decimal(
            item.estimated_gross_profit
        )
        asin_group[asin_key]["inventory"] = _to_decimal(asin_group[asin_key]["inventory"]) + _to_decimal(item.inventory)
        asin_group[asin_key]["sales_num"] = _to_decimal(asin_group[asin_key]["sales_num"]) + _to_decimal(item.sales_num)
        asin_group[asin_key]["inventory_clearance"] = _to_decimal(asin_group[asin_key]["inventory_clearance"]) + _to_decimal(
            item.inventory_clearance
        )
        asin_group[asin_key]["inventory_disposal"] = _to_decimal(asin_group[asin_key]["inventory_disposal"]) + _to_decimal(
            item.inventory_disposal
        )
        asin_group[asin_key]["inventory_remove"] = _to_decimal(asin_group[asin_key]["inventory_remove"]) + _to_decimal(
            item.inventory_remove
        )
        asin_group[asin_key]["aged_inv_charged_qty"] = _to_decimal(asin_group[asin_key]["aged_inv_charged_qty"]) + _to_decimal(
            item.aged_inv_charged_qty
        )
        asin_group[asin_key]["aged_inv_surcharge_total"] = _to_decimal(
            asin_group[asin_key]["aged_inv_surcharge_total"]
        ) + _to_decimal(item.aged_inv_surcharge_total)
        asin_group[asin_key]["storage_util_charged_qty"] = _to_decimal(
            asin_group[asin_key]["storage_util_charged_qty"]
        ) + _to_decimal(item.storage_util_charged_qty)
        asin_group[asin_key]["storage_util_surcharge_total"] = _to_decimal(
            asin_group[asin_key]["storage_util_surcharge_total"]
        ) + _to_decimal(item.storage_util_surcharge_total)
        asin_group[asin_key]["sponsored_prod_charged_qty"] = _to_decimal(
            asin_group[asin_key]["sponsored_prod_charged_qty"]
        ) + _to_decimal(item.sponsored_prod_charged_qty)

    keyword_text = (keyword or "").strip().lower()
    if keyword_text:
        asin_group = {
            k: v
            for k, v in asin_group.items()
            if keyword_text in str(v.get("asin", "")).lower() or keyword_text in str(v.get("sku", "")).lower()
        }

    ranked_profit = sorted(
        asin_group.values(),
        key=lambda item: _to_decimal(item["estimated_gross_profit"]),
        reverse=True,
    )
    top_asins = [
        {
            "asin": str(item["asin"]),
            "sku": str(item["sku"]),
            "gmv": _num(_q3(_to_decimal(item["gmv"]))),
            "estimated_gross_profit": _num(_q3(_to_decimal(item["estimated_gross_profit"]))),
            "inventory": _num(_q3(_to_decimal(item["inventory"]))),
            "sales_num": _num(_q3(_to_decimal(item["sales_num"]))),
            "inventory_gmv_ratio": _num(_q6(_safe_div(_to_decimal(item["gmv"]), _to_decimal(item["inventory"]))))
            if _to_decimal(item["inventory"]) != Decimal("0")
            else None,
        }
        for item in ranked_profit[:top_n]
    ]

    contributors = sorted(top_asins, key=lambda item: _to_decimal(item["estimated_gross_profit"]), reverse=True)[:10]
    drags = sorted(top_asins, key=lambda item: _to_decimal(item["estimated_gross_profit"]))[:10]

    asin_inventory_bars = [
        {
            "asin": str(item["asin"]),
            "sku": str(item["sku"]),
            "inventory": _num(_q3(_to_decimal(item["inventory"]))),
        }
        for item in sorted(asin_group.values(), key=lambda x: _to_decimal(x["inventory"]), reverse=True)[:top_n]
    ]
    asin_turnover_bars = [
        {
            "asin": str(item["asin"]),
            "sku": str(item["sku"]),
            "inventory": _num(_q3(_to_decimal(item["inventory"]))),
            "sales_num": _num(_q3(_to_decimal(item["sales_num"]))),
            "turnover_months": _num(
                _q6(
                    _safe_div(
                        _to_decimal(item["inventory"]),
                        _to_decimal(item["sales_num"]),
                    )
                )
            )
            if _to_decimal(item["sales_num"]) != Decimal("0")
            else None,
        }
        for item in sorted(
            [row for row in asin_group.values() if _to_decimal(row["inventory"]) > Decimal("20")],
            key=lambda x: _safe_div(_to_decimal(x["inventory"]), _to_decimal(x["sales_num"])) or Decimal("0"),
            reverse=True,
        )[:top_n]
    ]
    disposal_inventory_asins = [
        {
            "asin": str(item["asin"]),
            "sku": str(item["sku"]),
            "disposal_qty": _num(
                _q3(
                    _to_decimal(item["inventory_clearance"])
                    + _to_decimal(item["inventory_disposal"])
                    + _to_decimal(item["inventory_remove"])
                )
            ),
        }
        for item in sorted(
            asin_group.values(),
            key=lambda x: (
                _to_decimal(x["inventory_clearance"])
                + _to_decimal(x["inventory_disposal"])
                + _to_decimal(x["inventory_remove"])
            ),
            reverse=True,
        )[:top_n]
    ]
    aged_inventory_asins = [
        {
            "asin": str(item["asin"]),
            "aged_inv_charged_qty": _num(_q3(_to_decimal(item["aged_inv_charged_qty"]))),
            "aged_inv_surcharge_total": _num(_q3(_to_decimal(item["aged_inv_surcharge_total"]))),
        }
        for item in sorted(
            asin_group.values(),
            key=lambda x: _to_decimal(x["aged_inv_charged_qty"]),
            reverse=True,
        )[:top_n]
    ]
    storage_utilization_asins = [
        {
            "asin": str(item["asin"]),
            "storage_util_charged_qty": _num(_q3(_to_decimal(item["storage_util_charged_qty"]))),
            "storage_util_surcharge_total": _num(_q3(_to_decimal(item["storage_util_surcharge_total"]))),
        }
        for item in sorted(
            asin_group.values(),
            key=lambda x: _to_decimal(x["storage_util_surcharge_total"]),
            reverse=True,
        )[:top_n]
    ]
    ad_efficiency_asins = [
        {
            "asin": str(item["asin"]),
            "sponsored_prod_charged_qty": _num(_q3(_to_decimal(item["sponsored_prod_charged_qty"]))),
            "sales_num": _num(_q3(_to_decimal(item["sales_num"]))),
            "sales_per_click": _num(
                _q6(
                    _safe_div(
                        _to_decimal(item["sales_num"]),
                        _to_decimal(item["sponsored_prod_charged_qty"]),
                        "0.000001",
                    )
                    or Decimal("0")
                )
            ),
        }
        for item in sorted(
            asin_group.values(),
            key=lambda x: (
                _safe_div(
                    _to_decimal(x["sales_num"]),
                    _to_decimal(x["sponsored_prod_charged_qty"]),
                    "0.000001",
                )
                or Decimal("0")
            ),
            reverse=True,
        )[:top_n]
    ]
    asin_contribution_values = [
        _safe_div(_to_decimal(item["gmv"]), _to_decimal(item["inventory"])) or Decimal("0")
        for item in asin_group.values()
    ]
    asin_contribution_bars = [
        {
            "asin": str(item["asin"]),
            "sku": str(item["sku"]),
            "contribution_rate": _num(_q6(_safe_div(_to_decimal(item["gmv"]), _to_decimal(item["inventory"]))))
            if _to_decimal(item["inventory"]) != Decimal("0")
            else None,
        }
        for item in sorted(
            asin_group.values(),
            key=lambda x: _safe_div(_to_decimal(x["gmv"]), _to_decimal(x["inventory"])) or Decimal("0"),
            reverse=True,
        )[:top_n]
    ]
    asin_contribution_avg_line = None
    if asin_contribution_values:
        asin_contribution_avg_line = _num(
            _q6(sum(asin_contribution_values, Decimal("0")) / Decimal(len(asin_contribution_values)))
        )

    inventory_fee = sum((_to_decimal(item.inventory) for item in product_records), Decimal("0"))
    marketing_fee = sum((_to_decimal(item.marketing_fee) for item in product_records), Decimal("0"))
    refund_fee = sum((_to_decimal(item.sales_refund) for item in product_records), Decimal("0"))
    inventory_disposal_fee = sum((_to_decimal(item.inventory_disposal) for item in product_records), Decimal("0"))
    platform_cost_total = inventory_fee + marketing_fee + refund_fee + inventory_disposal_fee
    gmv_total = _to_decimal(summary.get("gmv"))

    platform_cost_breakdown = {
        "inventory_fee": _num(_q3(inventory_fee)),
        "marketing_fee": _num(_q3(marketing_fee)),
        "refund_fee": _num(_q3(refund_fee)),
        "inventory_disposal_fee": _num(_q3(inventory_disposal_fee)),
        "platform_cost_total": _num(_q3(platform_cost_total)),
        "inventory_fee_rate": _num(_q6(_safe_div(inventory_fee, gmv_total))) if gmv_total != Decimal("0") else None,
        "marketing_rate": _num(_q6(_safe_div(marketing_fee, gmv_total))) if gmv_total != Decimal("0") else None,
        "refund_fee_rate": _num(_q6(_safe_div(refund_fee, gmv_total))) if gmv_total != Decimal("0") else None,
        "inventory_disposal_fee_rate": _num(_q6(_safe_div(inventory_disposal_fee, gmv_total)))
        if gmv_total != Decimal("0")
        else None,
    }

    month_for_market = period_start if (period_start is not None and period_end == period_start) else None
    if month_for_market is None and store_records:
        month_for_market = max((item.period_month for item in store_records), default=None)

    market_stmt = (
        select(FactProductMonth, Store)
        .join(Store, Store.id == FactProductMonth.store_id)
        .where(FactProductMonth.is_deleted == 0)
        .where(FactProductMonth.is_active == 1)
        .where(Store.marketplace == store_row.marketplace)
    )
    if month_for_market is not None:
        market_stmt = market_stmt.where(FactProductMonth.period_month == month_for_market)
    elif period_start is not None:
        market_stmt = market_stmt.where(FactProductMonth.period_month >= period_start)
    if month_for_market is None and period_end is not None:
        market_stmt = market_stmt.where(FactProductMonth.period_month <= period_end)

    market_rows = db.execute(market_stmt).all()
    market_group: dict[int, dict[str, Decimal | str]] = {}
    for fact_row, store_item in market_rows:
        sid = fact_row.store_id
        if sid not in market_group:
            market_group[sid] = {
                "store_name": store_item.store_name,
                "gmv": Decimal("0"),
                "payment": Decimal("0"),
                "estimated_gross_profit": Decimal("0"),
                "ad_fee": Decimal("0"),
                "inventory": Decimal("0"),
                "inventory_clearance": Decimal("0"),
                "inventory_disposal": Decimal("0"),
                "inventory_remove": Decimal("0"),
            }
        g = market_group[sid]
        g["gmv"] += _to_decimal(fact_row.gmv)
        g["payment"] += _to_decimal(fact_row.payment)
        g["estimated_gross_profit"] += _to_decimal(fact_row.estimated_gross_profit)
        g["ad_fee"] += _to_decimal(fact_row.ad_fee)
        g["inventory"] += _to_decimal(fact_row.inventory)
        g["inventory_clearance"] += _to_decimal(fact_row.inventory_clearance)
        g["inventory_disposal"] += _to_decimal(fact_row.inventory_disposal)
        g["inventory_remove"] += _to_decimal(fact_row.inventory_remove)

    def _build_market_rows(metric_name: str, value_getter):
        rows: list[dict[str, str | None]] = []
        vals: list[Decimal] = []
        for sid, val in market_group.items():
            metric_val = value_getter(val)
            rows.append(
                {
                    "store_id": str(sid),
                    "store_name": str(val["store_name"]),
                    metric_name: _num(_q6(metric_val)) if metric_name.endswith("_rate") else _num(_q3(metric_val)),
                }
            )
            vals.append(metric_val)
        rows.sort(key=lambda item: _to_decimal(item[metric_name]), reverse=True)
        avg_line = None
        if vals:
            avg_dec = sum(vals, Decimal("0")) / Decimal(len(vals))
            avg_line = _num(_q6(avg_dec)) if metric_name.endswith("_rate") else _num(_q3(avg_dec))
        return {"rows": rows, "avg_line": avg_line}

    market_profit = _build_market_rows("estimated_gross_profit", lambda x: _to_decimal(x["estimated_gross_profit"]))
    market_profit_rate = _build_market_rows(
        "profit_rate",
        lambda x: _safe_div(_to_decimal(x["estimated_gross_profit"]), _to_decimal(x["gmv"])) or Decimal("0"),
    )
    market_payment_rate = _build_market_rows(
        "payment_rate",
        lambda x: _safe_div(_to_decimal(x["payment"]), _to_decimal(x["gmv"])) or Decimal("0"),
    )
    market_ad_gmv_rate = _build_market_rows(
        "ad_gmv_rate",
        lambda x: _safe_div(_to_decimal(x["ad_fee"]), _to_decimal(x["gmv"])) or Decimal("0"),
    )
    market_disposal_qty = _build_market_rows(
        "disposal_qty",
        lambda x: _to_decimal(x["inventory_clearance"]) + _to_decimal(x["inventory_disposal"]) + _to_decimal(x["inventory_remove"]),
    )
    market_inventory_gmv_ratio = _build_market_rows(
        "inventory_gmv_ratio",
        lambda x: _safe_div(_to_decimal(x["gmv"]), _to_decimal(x["inventory"])) or Decimal("0"),
    )

    aged_qty_total = sum((_to_decimal(item.aged_inv_charged_qty) for item in product_records), Decimal("0"))
    aged_fee_total = sum((_to_decimal(item.aged_inv_surcharge_total) for item in product_records), Decimal("0"))
    storage_qty_total = sum((_to_decimal(item.storage_util_charged_qty) for item in product_records), Decimal("0"))
    storage_fee_total = sum((_to_decimal(item.storage_util_surcharge_total) for item in product_records), Decimal("0"))
    ad_click_total = sum((_to_decimal(item.sponsored_prod_charged_qty) for item in product_records), Decimal("0"))
    sales_num_total = sum((_to_decimal(item.sales_num) for item in product_records), Decimal("0"))
    diagnosis_tips: list[str] = []
    if aged_qty_total > Decimal("0") or aged_fee_total > Decimal("0"):
        diagnosis_tips.append(
            f"存在超龄库存：数量 {_num(_q3(aged_qty_total))}，费用 {_num(_q3(aged_fee_total))}"
        )
    if storage_qty_total > Decimal("0") or storage_fee_total > Decimal("0"):
        diagnosis_tips.append(
            f"仓储利用率偏低：低效库存 {_num(_q3(storage_qty_total))}，附加费 {_num(_q3(storage_fee_total))}"
        )
    if ad_click_total > Decimal("0") and sales_num_total < ad_click_total:
        diagnosis_tips.append(
            f"广告利用率偏低：广告点击 {_num(_q3(ad_click_total))}，销量 {_num(_q3(sales_num_total))}"
        )

    if market_rows:
        market_count = Decimal(len(market_rows))
        market_avg = {
            "marketplace": store_row.marketplace,
            "marketing_rate": _num(
                _q6(sum((_to_decimal(item.marketing_rate) for item, _ in market_rows), Decimal("0")) / market_count)
            ),
            "refund_rate": _num(
                _q6(sum((_to_decimal(item.refund_rate) for item, _ in market_rows), Decimal("0")) / market_count)
            ),
            "inventory_fee_rate": _num(
                _q6(sum((_to_decimal(item.inventory_gmv_ratio) for item, _ in market_rows), Decimal("0")) / market_count)
            ),
            "disposal_fee_rate": _num(
                _q6(sum((_to_decimal(item.disposal_inventory_rate) for item, _ in market_rows), Decimal("0")) / market_count)
            ),
        }
    else:
        market_avg = {
            "marketplace": store_row.marketplace,
            "marketing_rate": None,
            "refund_rate": None,
            "inventory_fee_rate": None,
            "disposal_fee_rate": None,
        }

    turnover_months = _to_decimal(summary.get("turnover_months"))
    disposal_inventory_rate = _to_decimal(summary.get("disposal_inventory_rate"))
    payment_rate = _safe_div(_to_decimal(summary.get("payment")), _to_decimal(summary.get("gmv")), "0.000001")
    disposal_total = sum(
        (
            _to_decimal(item["inventory_clearance"])
            + _to_decimal(item["inventory_disposal"])
            + _to_decimal(item["inventory_remove"])
        )
        for item in asin_group.values()
    )
    sales_num_total = _to_decimal(summary.get("sales_num"))
    gross_profit_total = _to_decimal(summary.get("gross_profit"))

    diagnosis_items: list[dict[str, str]] = []
    if payment_rate is not None and payment_rate < Decimal("0.4"):
        diagnosis_items.append(
            {
                "item": "回款率过低",
                "current": _num(_q6(payment_rate)) or "0.000000",
                "threshold": "< 0.400000",
                "severity": "HIGH",
            }
        )
    if disposal_total > Decimal("10"):
        diagnosis_items.append(
            {
                "item": "弃置库存过多",
                "current": _num(_q3(disposal_total)) or "0.000",
                "threshold": "> 10.000",
                "severity": "HIGH",
            }
        )
    if turnover_months > Decimal("5") and _to_decimal(summary.get("inventory")) > Decimal("10"):
        diagnosis_items.append(
            {
                "item": "库存周转过慢",
                "current": _num(_q6(turnover_months)) or "0.000000",
                "threshold": "> 5.000000",
                "severity": "MEDIUM",
            }
        )
    if sales_num_total < Decimal("5"):
        diagnosis_items.append(
            {
                "item": "滞销风险",
                "current": _num(_q3(sales_num_total)) or "0.000",
                "threshold": "< 5.000",
                "severity": "MEDIUM",
            }
        )
    if gross_profit_total < Decimal("0"):
        diagnosis_items.append(
            {
                "item": "店铺亏损",
                "current": _num(_q3(gross_profit_total)) or "0.000",
                "threshold": "< 0.000",
                "severity": "HIGH",
            }
        )

    diagnosis_tips = [
        f"{item['item']}（当前={item['current']}，阈值{item['threshold']}）"
        for item in diagnosis_items
    ]

    if turnover_months >= Decimal("3") or disposal_inventory_rate >= Decimal("0.1"):
        inventory_risk_status = "HIGH"
    elif turnover_months >= Decimal("2") or disposal_inventory_rate >= Decimal("0.05"):
        inventory_risk_status = "MEDIUM"
    else:
        inventory_risk_status = "LOW"

    cost_platforms_total = sum((_to_decimal(item.cost_platforms) for item in store_records), Decimal("0"))
    gmv_composition = {
        "sales_amount": summary.get("gmv"),
        "platform_side_cost": _num(_q3(cost_platforms_total)),
        "logistics_cost": _num(_q3(sum((_to_decimal(item.total_intl_fee) for item in product_records), Decimal("0")))),
        "product_cost": _num(_q3(sum((_to_decimal(item.total_product_cost) for item in product_records), Decimal("0")))),
        "remaining_profit_space": summary.get("estimated_gross_profit"),
    }

    return {
        "store_id": store_row.id,
        "store_name": store_row.store_name,
        "summary": summary,
        "top_asins": top_asins,
        "top_contributors": contributors,
        "top_drags": drags,
        "asin_inventory_bars": asin_inventory_bars,
        "asin_turnover_bars": asin_turnover_bars,
        "disposal_inventory_asins": disposal_inventory_asins,
        "aged_inventory_asins": aged_inventory_asins,
        "storage_utilization_asins": storage_utilization_asins,
        "ad_efficiency_asins": ad_efficiency_asins,
        "asin_contribution_bars": {
            "rows": asin_contribution_bars,
            "avg_line": asin_contribution_avg_line,
        },
        "gmv_composition": gmv_composition,
        "platform_cost_breakdown": platform_cost_breakdown,
        "market_avg_rates": market_avg,
        "market_profit": market_profit,
        "market_profit_rate": market_profit_rate,
        "market_payment_rate": market_payment_rate,
        "market_ad_gmv_rate": market_ad_gmv_rate,
        "market_disposal_qty": market_disposal_qty,
        "market_inventory_gmv_ratio": market_inventory_gmv_ratio,
        "diagnosis_tips": diagnosis_tips,
        "inventory_risk_status": inventory_risk_status,
        "diagnosis_items": diagnosis_items,
        "diagnosis_tips": diagnosis_tips,
        "marketplace": store_row.marketplace,
        "period_month": month_for_market.isoformat() if month_for_market else None,
    }

def personal_performance_rank(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    store_id: int | None,
    period_start: date | None,
    period_end: date | None,
    limit: int,
) -> dict[str, Any]:
    if limit <= 0 or limit > 100:
        raise QueryValidationError("limit must be between 1 and 100")
    _validate_period_range(period_start, period_end)

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    scoped_store_ids = _normalize_store_filter(allowed_store_ids, store_id)

    stmt = (
        select(FactStoreMonth, ImportBatch.uploaded_by)
        .join(ImportBatch, ImportBatch.id == FactStoreMonth.batch_id)
        .where(FactStoreMonth.is_deleted == 0)
        .where(FactStoreMonth.is_active == 1)
    )
    if scoped_store_ids is not None:
        if len(scoped_store_ids) == 0:
            return {"ranking": [], "my_rank": None}
        stmt = stmt.where(FactStoreMonth.store_id.in_(scoped_store_ids))
    if period_start is not None:
        stmt = stmt.where(FactStoreMonth.period_month >= period_start)
    if period_end is not None:
        stmt = stmt.where(FactStoreMonth.period_month <= period_end)

    data_rows = db.execute(stmt).all()

    grouped: dict[int, dict[str, Any]] = {}
    for fact_row, uploaded_by in data_rows:
        if uploaded_by not in grouped:
            grouped[uploaded_by] = {
                "user_id": uploaded_by,
                "batch_ids": set(),
                "store_ids": set(),
                "gmv": Decimal("0"),
                "payment": Decimal("0"),
                "estimated_gross_profit": Decimal("0"),
            }
        g = grouped[uploaded_by]
        g["batch_ids"].add(fact_row.batch_id)
        g["store_ids"].add(fact_row.store_id)
        g["gmv"] += _to_decimal(fact_row.gmv)
        g["payment"] += _to_decimal(fact_row.payment)
        g["estimated_gross_profit"] += _to_decimal(fact_row.estimated_gross_profit)

    if not grouped:
        return {"ranking": [], "my_rank": None}

    user_map = {
        item.id: item.username
        for item in db.scalars(select(SysUser).where(SysUser.id.in_(list(grouped.keys())))).all()
    }

    ranking = sorted(grouped.values(), key=lambda item: item["estimated_gross_profit"], reverse=True)
    ranking_data = []
    my_rank = None
    for idx, item in enumerate(ranking, start=1):
        entry = {
            "rank": idx,
            "user_id": item["user_id"],
            "username": user_map.get(item["user_id"], str(item["user_id"])),
            "task_count": len(item["batch_ids"]),
            "store_count": len(item["store_ids"]),
            "gmv": _num(_q3(item["gmv"])),
            "payment": _num(_q3(item["payment"])),
            "estimated_gross_profit": _num(_q3(item["estimated_gross_profit"])),
            "profit_rate": _num(_q6(_safe_div(item["estimated_gross_profit"], item["gmv"]))) if item["gmv"] != Decimal("0") else None,
        }
        ranking_data.append(entry)
        if item["user_id"] == user_id:
            my_rank = idx

    my_stmt = (
        select(FactStoreMonth)
        .join(ImportBatch, ImportBatch.id == FactStoreMonth.batch_id)
        .where(FactStoreMonth.is_deleted == 0)
        .where(FactStoreMonth.is_active == 1)
        .where(ImportBatch.uploaded_by == user_id)
    )
    if scoped_store_ids is not None:
        if len(scoped_store_ids) == 0:
            return {
                "ranking": ranking_data[:limit],
                "my_rank": my_rank,
                "monthly_trends": [],
                "improvement_status": "基本稳定",
            }
        my_stmt = my_stmt.where(FactStoreMonth.store_id.in_(scoped_store_ids))
    if period_start is not None:
        my_stmt = my_stmt.where(FactStoreMonth.period_month >= period_start)
    if period_end is not None:
        my_stmt = my_stmt.where(FactStoreMonth.period_month <= period_end)

    my_rows = list(db.scalars(my_stmt.order_by(FactStoreMonth.period_month.asc())).all())
    month_group: dict[date, dict[str, Decimal]] = {}
    for item in my_rows:
        month_group.setdefault(
            item.period_month,
            {"gmv": Decimal("0"), "payment": Decimal("0"), "estimated_gross_profit": Decimal("0")},
        )
        month_group[item.period_month]["gmv"] += _to_decimal(item.gmv)
        month_group[item.period_month]["payment"] += _to_decimal(item.payment)
        month_group[item.period_month]["estimated_gross_profit"] += _to_decimal(item.estimated_gross_profit)
    monthly_trends: list[dict[str, str | None]] = []
    for month in sorted(month_group.keys()):
        g = month_group[month]
        monthly_trends.append(
            {
                "period_month": month.isoformat(),
                "gmv": _num(_q3(g["gmv"])),
                "payment": _num(_q3(g["payment"])),
                "estimated_gross_profit": _num(_q3(g["estimated_gross_profit"])),
                "profit_rate": _num(_q6(_safe_div(g["estimated_gross_profit"], g["gmv"]))) if g["gmv"] != Decimal("0") else None,
            }
        )

    recent = [Decimal(item["estimated_gross_profit"] or "0") for item in monthly_trends[-3:]]
    improvement_status = "基本稳定"
    if len(recent) >= 3 and recent[0] < recent[1] < recent[2]:
        improvement_status = "持续改善"
    elif len(recent) >= 3 and recent[0] > recent[1] > recent[2]:
        improvement_status = "持续承压"

    return {
        "ranking": ranking_data[:limit],
        "my_rank": my_rank,
        "monthly_trends": monthly_trends,
        "improvement_status": improvement_status,
    }



