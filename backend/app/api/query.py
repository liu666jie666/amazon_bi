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
from app.models.fact import FactProductMonth
from app.models.fact import FactStoreMonth
from app.services.query_service import QueryForbiddenError
from app.services.query_service import QueryValidationError
from app.services.query_service import asin_diagnosis
from app.services.query_service import get_product_profit_bars
from app.services.query_service import get_product_profit_pies
from app.services.query_service import get_product_profit_summary
from app.services.query_service import get_product_profit_trends
from app.services.query_service import get_store_profit_bars
from app.services.query_service import get_store_profit_pies
from app.services.query_service import get_store_profit_summary
from app.services.query_service import get_store_profit_trends
from app.services.query_service import list_product_performance
from app.services.query_service import list_store_performance
from app.services.query_service import personal_performance_rank
from app.services.query_service import search_asin
from app.services.query_service import store_diagnosis

router = APIRouter(prefix="/query", tags=["query"])


def _fact_product_to_dict(item: FactProductMonth) -> dict:
    def _num(value):
        return format(value, "f") if value is not None else None

    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "store_id": item.store_id,
        "period_month": item.period_month.isoformat() if item.period_month else None,
        "asin": item.asin,
        "sku": item.sku,
        "title": item.title,
        "gmv": _num(item.gmv),
        "payment": _num(item.payment),
        "total_cost": _num(item.total_cost),
        "gross_profit": _num(item.gross_profit),
        "estimated_gross_profit": _num(item.estimated_gross_profit),
        "sales_num": _num(item.sales_num),
        "sales_net": _num(item.sales_net),
        "sales_refund": _num(item.sales_refund),
        "marketing_fee": _num(item.marketing_fee),
        "inventory": _num(item.inventory),
        "inventory_disposal": _num(item.inventory_disposal),
        "payment_rate": _num(item.payment_rate),
        "profit_rate": _num(item.profit_rate),
        "refund_rate": _num(item.refund_rate),
        "marketing_rate": _num(item.marketing_rate),
        "avg_order_price": _num(item.avg_order_price),
        "inventory_gmv_ratio": _num(item.inventory_gmv_ratio),
        "turnover_months": _num(item.turnover_months),
        "disposal_inventory_rate": _num(item.disposal_inventory_rate),
    }


def _fact_store_to_dict(item: FactStoreMonth) -> dict:
    def _num(value):
        return format(value, "f") if value is not None else None

    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "store_id": item.store_id,
        "period_month": item.period_month.isoformat() if item.period_month else None,
        "gmv": _num(item.gmv),
        "payment": _num(item.payment),
        "total_cost": _num(item.total_cost),
        "gross_profit": _num(item.gross_profit),
        "estimated_gross_profit": _num(item.estimated_gross_profit),
        "sales_num": _num(item.sales_num),
        "inventory": _num(item.inventory),
        "inventory_disposal": _num(item.inventory_disposal),
        "payment_rate": _num(item.payment_rate),
        "profit_rate": _num(item.profit_rate),
        "refund_rate": _num(item.refund_rate),
        "marketing_rate": _num(item.marketing_rate),
        "avg_order_price": _num(item.avg_order_price),
        "inventory_gmv_ratio": _num(item.inventory_gmv_ratio),
        "turnover_months": _num(item.turnover_months),
        "disposal_inventory_rate": _num(item.disposal_inventory_rate),
    }


def _chart_payload(
    *,
    chart_type: str,
    dimensions: list[str],
    metrics: list[str],
    rows: list[dict],
) -> dict:
    return {
        "chartType": chart_type,
        "dimensions": dimensions,
        "metrics": metrics,
        "rows": rows,
    }


@router.get("/product-performance", summary="Product Performance List")
def list_product_performance_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    asin: str | None = Query(default=None),
    sku: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    sortOrder: str | None = Query(default=None),
    includeInactive: bool = Query(default=False),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_product_performance(
            db,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
            asin=asin,
            sku=sku,
            keyword=keyword,
            sort_by=sortBy,
            sort_order=sortOrder,
            include_inactive=includeInactive,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    return success_response(
        data={"list": [_fact_product_to_dict(item) for item in rows], "total": total, "pageNo": pageNo, "pageSize": pageSize},
        request_id=get_request_id(request),
    )


@router.get("/store-performance", summary="Store Performance List")
def list_store_performance_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    keyword: str | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    sortOrder: str | None = Query(default=None),
    includeInactive: bool = Query(default=False),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_store_performance(
            db,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
            keyword=keyword,
            sort_by=sortBy,
            sort_order=sortOrder,
            include_inactive=includeInactive,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    return success_response(
        data={"list": [_fact_store_to_dict(item) for item in rows], "total": total, "pageNo": pageNo, "pageSize": pageSize},
        request_id=get_request_id(request),
    )


@router.get("/product-profit/summary", summary="Product Profit Summary")
def product_profit_summary_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = get_product_profit_summary(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/product-profit/trends", summary="Product Profit Trends")
def product_profit_trends_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = get_product_profit_trends(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=_chart_payload(
            chart_type="trend",
            dimensions=["period_month"],
            metrics=["gmv", "payment", "total_cost", "estimated_gross_profit", "profit_rate"],
            rows=rows,
        ),
        request_id=get_request_id(request),
    )


@router.get("/product-profit/pies", summary="Product Profit Pie Data")
def product_profit_pies_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = get_product_profit_pies(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=_chart_payload(
            chart_type="pie",
            dimensions=["store_name"],
            metrics=["estimated_gross_profit"],
            rows=rows,
        ),
        request_id=get_request_id(request),
    )


@router.get("/product-profit/bars", summary="Product Profit Bar Data")
def product_profit_bars_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = get_product_profit_bars(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
            limit=limit,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=_chart_payload(
            chart_type="bar",
            dimensions=["asin", "sku"],
            metrics=["estimated_gross_profit"],
            rows=rows,
        ),
        request_id=get_request_id(request),
    )


@router.get("/store-profit/summary", summary="Store Profit Summary")
def store_profit_summary_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = get_store_profit_summary(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/store-profit/trends", summary="Store Profit Trends")
def store_profit_trends_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = get_store_profit_trends(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=_chart_payload(
            chart_type="trend",
            dimensions=["period_month"],
            metrics=["gmv", "payment", "total_cost", "estimated_gross_profit", "profit_rate"],
            rows=rows,
        ),
        request_id=get_request_id(request),
    )


@router.get("/store-profit/pies", summary="Store Profit Pie Data")
def store_profit_pies_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = get_store_profit_pies(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=_chart_payload(
            chart_type="pie",
            dimensions=["store_name"],
            metrics=["estimated_gross_profit"],
            rows=rows,
        ),
        request_id=get_request_id(request),
    )


@router.get("/store-profit/bars", summary="Store Profit Bar Data")
def store_profit_bars_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = get_store_profit_bars(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
            limit=limit,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=_chart_payload(
            chart_type="bar",
            dimensions=["store_name"],
            metrics=["estimated_gross_profit"],
            rows=rows,
        ),
        request_id=get_request_id(request),
    )


@router.get("/asin/search", summary="ASIN Search")
def asin_search_api(
    request: Request,
    q: str = Query(...),
    storeId: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = search_asin(
            db,
            user_id=current.user.id,
            roles=current.roles,
            keyword=q,
            store_id=storeId,
            limit=limit,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data={"list": data}, request_id=get_request_id(request))


@router.get("/asin-diagnosis", summary="ASIN Diagnosis")
def asin_diagnosis_api(
    request: Request,
    asin: str = Query(...),
    storeId: int | None = Query(default=None),
    sku: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = asin_diagnosis(
            db,
            user_id=current.user.id,
            roles=current.roles,
            asin=asin,
            store_id=storeId,
            sku=sku,
            keyword=keyword,
            period_start=periodStart,
            period_end=periodEnd,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/store-diagnosis", summary="Store Diagnosis")
def store_diagnosis_api(
    request: Request,
    storeId: int = Query(...),
    keyword: str | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    topN: int = Query(default=10, ge=1, le=100),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = store_diagnosis(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            keyword=keyword,
            period_start=periodStart,
            period_end=periodEnd,
            top_n=topN,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/personal-performance/rank", summary="Personal Performance Rank")
def personal_performance_rank_api(
    request: Request,
    storeId: int | None = Query(default=None),
    periodStart: date | None = Query(default=None),
    periodEnd: date | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR", "OPERATOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = personal_performance_rank(
            db,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_start=periodStart,
            period_end=periodEnd,
            limit=limit,
        )
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except QueryForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))
