from fastapi import APIRouter
from fastapi import Depends
from fastapi import File
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from fastapi import UploadFile
from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.api.deps import role_required
from app.core.config import get_settings
from app.core.database import get_db
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.models.import_job import ImportFile
from app.models.import_job import ImportSheet
from app.models.import_job import RawSourceCell
from app.models.import_job import RawSourceRow
from app.models.import_job import StgAmzStdRow
from app.models.fact import FactProductMonth
from app.models.fact import FactStoreMonth
from app.models.spec import Spec
from app.schemas.import_job import ImportBatchCreateRequest
from app.schemas.import_job import StgBulkSpecAssignRequest
from app.services.import_service import ImportForbiddenError
from app.services.import_service import ImportNotFoundError
from app.services.import_service import ImportExecutionError
from app.services.import_service import ImportValidationError
from app.services.import_service import create_import_batch
from app.services.import_service import create_import_file
from app.services.import_service import delete_import_batch
from app.services.import_service import auto_create_listings_from_stg
from app.services.import_service import get_auto_create_listings_result_for_user
from app.services.import_service import get_import_batch_for_user
from app.services.import_service import list_import_sheets_for_user
from app.services.import_service import list_import_batches
from app.services.import_service import list_raw_cells_for_user
from app.services.import_service import list_raw_rows_for_user
from app.services.import_service import list_stg_rows_for_user
from app.services.import_service import list_unmatched_stg_rows_for_user
from app.services.import_service import list_fact_product_month_for_user
from app.services.import_service import list_fact_store_month_for_user
from app.services.import_service import match_spec_and_fill_cost
from app.services.import_service import calculate_fact_product_month
from app.services.import_service import calculate_fact_store_month
from app.services.import_service import parse_raw_and_persist
from app.services.import_service import standardize_raw_to_stg
from app.services.import_service import bulk_assign_spec_for_stg_rows
from app.services.import_service import switch_batch_cover_active

router = APIRouter(prefix="/imports", tags=["import"])
settings = get_settings()


def _import_file_to_dict(item: ImportFile) -> dict:
    return {
        "id": item.id,
        "file_name": item.file_name,
        "file_ext": item.file_ext,
        "file_size": item.file_size,
        "file_hash": item.file_hash,
        "mime_type": item.mime_type,
        "storage_type": item.storage_type,
        "storage_path": item.storage_path,
        "uploaded_by": item.uploaded_by,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _import_sheet_to_dict(item: ImportSheet) -> dict:
    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "sheet_no": item.sheet_no,
        "sheet_name": item.sheet_name,
        "header_row_count": item.header_row_count,
        "data_start_row_no": item.data_start_row_no,
        "total_rows": item.total_rows,
        "total_cols": item.total_cols,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _raw_row_to_dict(item: RawSourceRow) -> dict:
    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "sheet_id": item.sheet_id,
        "row_no": item.row_no,
        "row_type": item.row_type,
        "raw_json": item.raw_json,
        "raw_text": item.raw_text,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _raw_cell_to_dict(item: RawSourceCell) -> dict:
    return {
        "id": item.id,
        "row_id": item.row_id,
        "col_index": item.col_index,
        "header_path": item.header_path,
        "original_header": item.original_header,
        "cell_type": item.cell_type,
        "cell_text": item.cell_text,
        "cell_numeric": format(item.cell_numeric, "f") if item.cell_numeric is not None else None,
        "cell_date": item.cell_date.isoformat() if item.cell_date else None,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _stg_row_to_dict(item: StgAmzStdRow, spec_name: str | None = None) -> dict:
    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "raw_row_id": item.raw_row_id,
        "store_id": item.store_id,
        "listing_id": item.listing_id,
        "spec_id": item.spec_id,
        "spec_name": spec_name,
        "asin": item.asin,
        "sku": item.sku,
        "date_m": item.date_m.isoformat() if item.date_m else None,
        "models": item.models,
        "title": item.title,
        "gmv": format(item.gmv, "f") if item.gmv is not None else None,
        "payment": format(item.payment, "f") if item.payment is not None else None,
        "currency_code": item.currency_code,
        "fx_rate_to_usd": format(item.fx_rate_to_usd, "f") if item.fx_rate_to_usd is not None else None,
        "gmv_usd": format(item.gmv_usd, "f") if item.gmv_usd is not None else None,
        "payment_usd": format(item.payment_usd, "f") if item.payment_usd is not None else None,
        "marketing_fee_usd": format(item.marketing_fee_usd, "f") if item.marketing_fee_usd is not None else None,
        "cost_platforms_usd": format(item.cost_platforms_usd, "f") if item.cost_platforms_usd is not None else None,
        "total_cost_usd": format(item.total_cost_usd, "f") if item.total_cost_usd is not None else None,
        "gross_profit_usd": format(item.gross_profit_usd, "f") if item.gross_profit_usd is not None else None,
        "estimated_gross_profit_usd": format(item.estimated_gross_profit_usd, "f")
        if item.estimated_gross_profit_usd is not None
        else None,
        "payment_rate": format(item.payment_rate, "f") if item.payment_rate is not None else None,
        "cost_platforms": format(item.cost_platforms, "f") if item.cost_platforms is not None else None,
        "sales_num": format(item.sales_num, "f") if item.sales_num is not None else None,
        "sales_net": format(item.sales_net, "f") if item.sales_net is not None else None,
        "sales_refund": format(item.sales_refund, "f") if item.sales_refund is not None else None,
        "fba_fee": format(item.fba_fee, "f") if item.fba_fee is not None else None,
        "amz_fee": format(item.amz_fee, "f") if item.amz_fee is not None else None,
        "marketing_fee": format(item.marketing_fee, "f") if item.marketing_fee is not None else None,
        "ad_fee": format(item.ad_fee, "f") if item.ad_fee is not None else None,
        "inventory": format(item.inventory, "f") if item.inventory is not None else None,
        "inventory_clearance": format(item.inventory_clearance, "f") if item.inventory_clearance is not None else None,
        "inventory_disposal": format(item.inventory_disposal, "f") if item.inventory_disposal is not None else None,
        "inventory_remove": format(item.inventory_remove, "f") if item.inventory_remove is not None else None,
        "aged_inv_surcharge_total": format(item.aged_inv_surcharge_total, "f")
        if item.aged_inv_surcharge_total is not None
        else None,
        "aged_inv_charged_qty": format(item.aged_inv_charged_qty, "f") if item.aged_inv_charged_qty is not None else None,
        "storage_util_surcharge_total": format(item.storage_util_surcharge_total, "f")
        if item.storage_util_surcharge_total is not None
        else None,
        "storage_util_charged_qty": format(item.storage_util_charged_qty, "f")
        if item.storage_util_charged_qty is not None
        else None,
        "sponsored_prod_charged_qty": format(item.sponsored_prod_charged_qty, "f")
        if item.sponsored_prod_charged_qty is not None
        else None,
        "asin_product": format(item.asin_product, "f") if item.asin_product is not None else None,
        "asin_intl_fee": format(item.asin_intl_fee, "f") if item.asin_intl_fee is not None else None,
        "refund_rate": format(item.refund_rate, "f") if item.refund_rate is not None else None,
        "match_status": item.match_status,
        "parse_status": item.parse_status,
        "parse_error": item.parse_error,
        "original_currency": item.currency_code,
        "cost_currency": "USD",
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


def _fact_product_row_to_dict(item: FactProductMonth) -> dict:
    def _num(value):
        return format(value, "f") if value is not None else None

    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "store_id": item.store_id,
        "period_month": item.period_month.isoformat() if item.period_month else None,
        "asin": item.asin,
        "sku": item.sku,
        "listing_id": item.listing_id,
        "spec_id": item.spec_id,
        "title": item.title,
        "gmv": _num(item.gmv),
        "payment": _num(item.payment),
        "cost_platforms": _num(item.cost_platforms),
        "sales_num": _num(item.sales_num),
        "sales_net": _num(item.sales_net),
        "sales_refund": _num(item.sales_refund),
        "fba_fee": _num(item.fba_fee),
        "amz_fee": _num(item.amz_fee),
        "marketing_fee": _num(item.marketing_fee),
        "ad_fee": _num(item.ad_fee),
        "inventory": _num(item.inventory),
        "inventory_clearance": _num(item.inventory_clearance),
        "inventory_disposal": _num(item.inventory_disposal),
        "inventory_remove": _num(item.inventory_remove),
        "aged_inv_surcharge_total": _num(item.aged_inv_surcharge_total),
        "aged_inv_charged_qty": _num(item.aged_inv_charged_qty),
        "storage_util_surcharge_total": _num(item.storage_util_surcharge_total),
        "storage_util_charged_qty": _num(item.storage_util_charged_qty),
        "sponsored_prod_charged_qty": _num(item.sponsored_prod_charged_qty),
        "unit_product_cost": _num(item.unit_product_cost),
        "unit_intl_fee": _num(item.unit_intl_fee),
        "cost_qty": _num(item.cost_qty),
        "total_product_cost": _num(item.total_product_cost),
        "total_intl_fee": _num(item.total_intl_fee),
        "total_cost": _num(item.total_cost),
        "gross_profit": _num(item.gross_profit),
        "estimated_gross_profit": _num(item.estimated_gross_profit),
        "payment_rate": _num(item.payment_rate),
        "profit_rate": _num(item.profit_rate),
        "refund_rate": _num(item.refund_rate),
        "marketing_rate": _num(item.marketing_rate),
        "avg_order_price": _num(item.avg_order_price),
        "inventory_gmv_ratio": _num(item.inventory_gmv_ratio),
        "turnover_months": _num(item.turnover_months),
        "disposal_inventory_rate": _num(item.disposal_inventory_rate),
        "cost_gmv_rate": _num(item.cost_gmv_rate),
        "ad_gmv_rate": _num(item.ad_gmv_rate),
        "is_active": item.is_active,
        "is_deleted": item.is_deleted,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


def _fact_store_row_to_dict(item: FactStoreMonth) -> dict:
    def _num(value):
        return format(value, "f") if value is not None else None

    return {
        "id": item.id,
        "batch_id": item.batch_id,
        "store_id": item.store_id,
        "period_month": item.period_month.isoformat() if item.period_month else None,
        "gmv": _num(item.gmv),
        "payment": _num(item.payment),
        "cost_platforms": _num(item.cost_platforms),
        "sales_num": _num(item.sales_num),
        "inventory": _num(item.inventory),
        "inventory_disposal": _num(item.inventory_disposal),
        "aged_inv_surcharge_total": _num(item.aged_inv_surcharge_total),
        "aged_inv_charged_qty": _num(item.aged_inv_charged_qty),
        "storage_util_surcharge_total": _num(item.storage_util_surcharge_total),
        "storage_util_charged_qty": _num(item.storage_util_charged_qty),
        "sponsored_prod_charged_qty": _num(item.sponsored_prod_charged_qty),
        "total_product_cost": _num(item.total_product_cost),
        "total_intl_fee": _num(item.total_intl_fee),
        "total_cost": _num(item.total_cost),
        "gross_profit": _num(item.gross_profit),
        "estimated_gross_profit": _num(item.estimated_gross_profit),
        "payment_rate": _num(item.payment_rate),
        "profit_rate": _num(item.profit_rate),
        "refund_rate": _num(item.refund_rate),
        "marketing_rate": _num(item.marketing_rate),
        "avg_order_price": _num(item.avg_order_price),
        "inventory_gmv_ratio": _num(item.inventory_gmv_ratio),
        "turnover_months": _num(item.turnover_months),
        "disposal_inventory_rate": _num(item.disposal_inventory_rate),
        "is_active": item.is_active,
        "is_deleted": item.is_deleted,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


@router.post("/files", summary="Upload Import File")
async def upload_import_file_api(
    request: Request,
    file: UploadFile = File(...),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    content = await file.read()
    try:
        item = create_import_file(
            db,
            filename=file.filename or "",
            content_type=file.content_type,
            content=content,
            uploaded_by=current.user.id,
            max_file_size=settings.max_import_file_size,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_import_file_to_dict(item), request_id=get_request_id(request))


@router.post("/batches", summary="Create Import Batch")
def create_import_batch_api(
    request: Request,
    payload: ImportBatchCreateRequest,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = create_import_batch(
            db,
            payload.model_dump(),
            uploaded_by=current.user.id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    file_item = db.scalar(select(ImportFile).where(ImportFile.id == item.file_id))
    data = {
        "id": item.id,
        "file_id": item.file_id,
        "file_name": file_item.file_name if file_item else None,
        "store_id": item.store_id,
        "report_type": item.report_type,
        "period_month": item.period_month.isoformat(),
        "status": item.status,
        "uploaded_by": item.uploaded_by,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches", summary="List Import Batches")
def list_import_batches_api(
    request: Request,
    storeId: int | None = Query(default=None),
    reportType: str | None = Query(default=None),
    status: str | None = Query(default=None),
    periodMonth: date | None = Query(default=None),
    includeDeleted: bool = Query(default=False),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_import_batches(
            db,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            filters={
                "store_id": storeId,
                "report_type": reportType,
                "status": status,
                "period_month": periodMonth,
                "include_deleted": includeDeleted,
            },
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    file_ids = sorted({row.file_id for row in rows})
    file_map = {
        item.id: item.file_name
        for item in db.scalars(select(ImportFile).where(ImportFile.id.in_(file_ids))).all()
    } if file_ids else {}

    data = {
        "list": [
            {
                "id": item.id,
                "file_id": item.file_id,
                "file_name": file_map.get(item.file_id),
                "store_id": item.store_id,
                "report_type": item.report_type,
                "period_month": item.period_month.isoformat(),
                "status": item.status,
                "uploaded_by": item.uploaded_by,
                "created_at": item.created_at.isoformat() if item.created_at else None,
                "updated_at": item.updated_at.isoformat() if item.updated_at else None,
            }
            for item in rows
        ],
        "total": total,
        "pageNo": pageNo,
        "pageSize": pageSize,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}", summary="Get Import Batch")
def get_import_batch_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = get_import_batch_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    file_item = db.scalar(select(ImportFile).where(ImportFile.id == item.file_id))
    data = {
        "id": item.id,
        "file_id": item.file_id,
        "file_name": file_item.file_name if file_item else None,
        "store_id": item.store_id,
        "report_type": item.report_type,
        "period_month": item.period_month.isoformat(),
        "status": item.status,
        "previous_active_batch_id": item.previous_active_batch_id,
        "total_rows": item.total_rows,
        "success_rows": item.success_rows,
        "failed_rows": item.failed_rows,
        "unmatched_spec_rows": item.unmatched_spec_rows,
        "unmapped_column_count": item.unmapped_column_count,
        "abnormal_amount_rows": item.abnormal_amount_rows,
        "error_message": item.error_message,
        "uploaded_by": item.uploaded_by,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.delete("/batches/{batch_id}", summary="Delete Import Batch")
def delete_import_batch_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_import_batch(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return success_response(data={"deleted": True}, request_id=get_request_id(request))


@router.post("/batches/{batch_id}/cover-switch", summary="Switch Batch Cover Active")
def switch_batch_cover_active_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = switch_batch_cover_active(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.post("/batches/{batch_id}/parse-raw", summary="Parse Raw Data")
def parse_raw_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = parse_raw_and_persist(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    data = {
        "id": item.id,
        "status": item.status,
        "error_message": item.error_message,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}/sheets", summary="List Import Sheets")
def list_import_sheets_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = list_import_sheets_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=[_import_sheet_to_dict(item) for item in rows],
        request_id=get_request_id(request),
    )


@router.get("/batches/{batch_id}/raw-rows", summary="List Raw Rows")
def list_raw_rows_api(
    request: Request,
    batch_id: int,
    sheetId: int | None = Query(default=None),
    rowType: str | None = Query(default=None),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_raw_rows_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            sheet_id=sheetId,
            row_type=rowType,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data={
            "list": [_raw_row_to_dict(item) for item in rows],
            "total": total,
            "pageNo": pageNo,
            "pageSize": pageSize,
        },
        request_id=get_request_id(request),
    )


@router.get("/raw-rows/{row_id}/cells", summary="List Raw Cells")
def list_raw_cells_api(
    request: Request,
    row_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows = list_raw_cells_for_user(
            db,
            row_id=row_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(
        data=[_raw_cell_to_dict(item) for item in rows],
        request_id=get_request_id(request),
    )


@router.post("/batches/{batch_id}/standardize", summary="Standardize Raw To STG")
def standardize_batch_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = standardize_raw_to_stg(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    data = {
        "id": item.id,
        "status": item.status,
        "success_rows": item.success_rows,
        "failed_rows": item.failed_rows,
        "error_message": item.error_message,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}/stg-rows", summary="List STG Rows")
def list_stg_rows_api(
    request: Request,
    batch_id: int,
    parseStatus: str | None = Query(default=None),
    matchStatus: str | None = Query(default=None),
    asin: str | None = Query(default=None),
    sku: str | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    sortOrder: str | None = Query(default=None),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_stg_rows_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            parse_status=parseStatus,
            match_status=matchStatus,
            asin=asin,
            sku=sku,
            sort_by=sortBy,
            sort_order=sortOrder,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    spec_ids = {item.spec_id for item in rows if item.spec_id is not None}
    spec_map = {
        item.id: item.spec_name_std
        for item in db.scalars(select(Spec).where(Spec.id.in_(spec_ids))).all()
    } if spec_ids else {}

    return success_response(
        data={
            "list": [_stg_row_to_dict(item, spec_map.get(item.spec_id)) for item in rows],
            "total": total,
            "pageNo": pageNo,
            "pageSize": pageSize,
        },
        request_id=get_request_id(request),
    )


@router.post("/batches/{batch_id}/match-spec-cost", summary="Match Spec And Fill Cost")
def match_spec_and_fill_cost_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = match_spec_and_fill_cost(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.post("/batches/{batch_id}/stg-rows/spec-bulk", summary="Bulk Assign Spec For STG Rows")
def bulk_assign_spec_for_stg_rows_api(
    request: Request,
    batch_id: int,
    payload: StgBulkSpecAssignRequest,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = bulk_assign_spec_for_stg_rows(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            row_ids=payload.row_ids,
            spec_id=payload.spec_id,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}/unmatched", summary="List Unmatched STG Rows")
def list_unmatched_stg_rows_api(
    request: Request,
    batch_id: int,
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_unmatched_stg_rows_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    spec_ids = {item.spec_id for item in rows if item.spec_id is not None}
    spec_map = {
        item.id: item.spec_name_std
        for item in db.scalars(select(Spec).where(Spec.id.in_(spec_ids))).all()
    } if spec_ids else {}

    return success_response(
        data={
            "list": [_stg_row_to_dict(item, spec_map.get(item.spec_id)) for item in rows],
            "total": total,
            "pageNo": pageNo,
            "pageSize": pageSize,
        },
        request_id=get_request_id(request),
    )


@router.post("/batches/{batch_id}/auto-create-listings", summary="Auto Create Listings From STG")
def auto_create_listings_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = auto_create_listings_from_stg(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}/auto-create-listings/result", summary="Get Auto Create Listings Result")
def get_auto_create_listings_result_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = get_auto_create_listings_result_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.post("/batches/{batch_id}/calculate-fact-product", summary="Calculate Fact Product Month")
def calculate_fact_product_api(
    request: Request,
    batch_id: int,
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = calculate_fact_product_month(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}/fact-product-month", summary="List Fact Product Month")
def list_fact_product_month_api(
    request: Request,
    batch_id: int,
    asin: str | None = Query(default=None),
    sku: str | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    sortOrder: str | None = Query(default=None),
    includeInactive: bool = Query(default=False),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_fact_product_month_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            filters={
                "asin": asin,
                "sku": sku,
                "sort_by": sortBy,
                "sort_order": sortOrder,
                "include_inactive": includeInactive,
            },
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    return success_response(
        data={
            "list": [_fact_product_row_to_dict(item) for item in rows],
            "total": total,
            "pageNo": pageNo,
            "pageSize": pageSize,
        },
        request_id=get_request_id(request),
    )


@router.post("/batches/{batch_id}/calculate-fact-store", summary="Calculate Fact Store Month")
def calculate_fact_store_api(
    request: Request,
    batch_id: int,
    storeId: int | None = Query(default=None),
    periodMonth: date | None = Query(default=None),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = calculate_fact_store_month(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            store_id=storeId,
            period_month=periodMonth,
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/batches/{batch_id}/fact-store-month", summary="List Fact Store Month")
def list_fact_store_month_api(
    request: Request,
    batch_id: int,
    storeId: int | None = Query(default=None),
    periodMonth: date | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    sortOrder: str | None = Query(default=None),
    includeInactive: bool = Query(default=False),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(role_required("ADMIN", "EDITOR")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rows, total = list_fact_store_month_for_user(
            db,
            batch_id=batch_id,
            user_id=current.user.id,
            roles=current.roles,
            page_no=pageNo,
            page_size=pageSize,
            filters={
                "store_id": storeId,
                "period_month": periodMonth,
                "sort_by": sortBy,
                "sort_order": sortOrder,
                "include_inactive": includeInactive,
            },
        )
    except ImportValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ImportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ImportForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    return success_response(
        data={
            "list": [_fact_store_row_to_dict(item) for item in rows],
            "total": total,
            "pageNo": pageNo,
            "pageSize": pageSize,
        },
        request_id=get_request_id(request),
    )
