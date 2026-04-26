import csv
import hashlib
import io
import json
import re
import warnings
from datetime import date
from datetime import datetime
from datetime import timedelta
from decimal import Decimal
from decimal import ROUND_HALF_UP
from typing import Any

from openpyxl import load_workbook
from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import and_
from sqlalchemy import asc
from sqlalchemy import desc
from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.exc import DataError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.exc import StatementError
from sqlalchemy.orm import Session

from app.models.import_job import ImportBatch
from app.models.import_job import ImportBatchAutoListingResult
from app.models.import_job import ImportFile
from app.models.import_job import ImportSheet
from app.models.import_job import RawSourceCell
from app.models.import_job import RawSourceRow
from app.models.import_job import StgAmzStdRow
from app.models.listing import ProductListing
from app.models.fact import FactProductMonth
from app.models.fact import FactStoreMonth
from app.models.audit_log import AuditLog
from app.models.spec import Spec
from app.models.spec import SpecRule
from app.models.store import Store
from app.models.store import StoreUser
from app.services.exchange_rate_service import ExchangeRateValidationError
from app.services.exchange_rate_service import resolve_fx_rate_to_usd

ALLOWED_FILE_EXTENSIONS = {"xlsx", "csv"}
VALID_BATCH_STATUS = {
    "CREATED",
    "FILE_SAVED",
    "PARSING",
    "RAW_SAVED",
    "STANDARDIZING",
    "STANDARDIZED",
    "MATCHING",
    "CALCULATING",
    "SUCCESS",
    "FAILED",
    "COVERED",
    "DELETING",
    "DELETED",
}
SUMMARY_KEYWORDS = {"total", "sum", "subtotal", "summary", "合计", "汇总", "总计"}
STANDARDIZING_LOCK_MINUTES = 30
STANDARD_FIELDS = {
    "asin": {"asin", "child asin"},
    "sku": {"sku", "msku", "seller sku"},
    "date_m": {"date", "month", "月份", "日期"},
    "models": {"model", "models", "型号", "款式", "variant"},
    "title": {"title", "商品标题", "标题", "product", "商品名称"},
    "gmv": {
        "gmv",
        "sales",
        "销售额",
        "订单金额",
        "总销售",
        "ordered product sales",
        "total sales",
        "净销售额（收入）",
        "总销售额（收入）",
        "销售总额（收入）",
    },
    "payment": {"payment", "到账", "回款", "net proceeds", "净收入", "total net proceeds", "净收入总计"},
    "payment_rate": {"payment_rate", "payment rate", "回款率", "到账率", "净收入率"},
    "cost_platforms": {"cost_platforms", "平台费用", "平台费", "other", "other transaction fees", "销售费用", "配送费用"},
    "sales_num": {"sales_num", "销量", "销售数量", "units ordered", "quantity", "售出的商品总数", "已收费商品数量"},
    "sales_net": {"sales_net", "净销量", "净销售额", "已售商品净数量"},
    "sales_refund": {"sales_refund", "退款额", "退款金额", "退款商品数量"},
    "fba_fee": {"fba_fee", "fba fee", "fba配送费", "亚马逊物流配送费用", "亚马逊物流基础配送费用"},
    "amz_fee": {"amz_fee", "amazon fee", "佣金", "亚马逊费用", "销售佣金"},
    "marketing_fee": {"marketing_fee", "推广费", "marketing", "销售广告成本"},
    "ad_fee": {"ad_fee", "广告费", "advertising", "sponsored products charge", "商品推广费用"},
    "coupon_fee": {"coupon_fee", "coupon", "coupon redemption fee"},
    "refund_man_fee": {"refund_man_fee", "refund administration fee"},
    "refund_op_fee": {"refund_op_fee", "refund commission", "commission on refunded sales"},
    "warehouse_fee_monthly": {"warehouse_fee_monthly", "monthly storage fee", "月度仓储费"},
    "disposal_fee": {"disposal_fee", "disposal complete", "disposal fee"},
    "remove_fee": {"remove_fee", "removal complete", "removal fee"},
    "inventory": {"inventory", "库存", "库存水平"},
    "inventory_clearance": {"inventory_clearance", "清仓库存", "清仓"},
    "inventory_disposal": {"inventory_disposal", "销毁库存", "销毁"},
    "inventory_remove": {"inventory_remove", "移除库存", "移除"},
    "asin_product": {"asin_product", "单件产品成本", "产品成本", "所售商品成本"},
    "asin_intl_fee": {"asin_intl_fee", "单件头程", "国际运费", "配送运输费用", "运费（卖家提供）"},
    "refund_rate": {"refund_rate", "refund rate", "退款率", "退货率"},
}


class ImportError(Exception):
    pass


class ImportValidationError(ImportError):
    pass


class ImportNotFoundError(ImportError):
    pass


class ImportForbiddenError(ImportError):
    pass


class ImportExecutionError(ImportError):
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


def _fit_ratio_9_6(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    q = value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    if q.copy_abs() > Decimal("999.999999"):
        return None
    return q


def _normalize_optional_text(value: str | None) -> str | None:
    text = (value or "").strip()
    return text or None


def _normalize_match_text(value: str | None, *, ignore_case: bool) -> str:
    text = (value or "").strip()
    return text.lower() if ignore_case else text


def _is_rule_matched(rule: SpecRule, input_text: str) -> bool:
    pattern = (rule.pattern_text or "").strip()
    if not pattern:
        return False
    if rule.rule_type == "EXACT":
        return _normalize_match_text(input_text, ignore_case=bool(rule.ignore_case)) == _normalize_match_text(
            pattern,
            ignore_case=bool(rule.ignore_case),
        )
    if rule.rule_type == "PREFIX":
        normalized_input = _normalize_match_text(input_text, ignore_case=bool(rule.ignore_case))
        normalized_pattern = _normalize_match_text(pattern, ignore_case=bool(rule.ignore_case))
        return normalized_input.startswith(normalized_pattern)
    if rule.rule_type == "REGEX":
        flags = re.IGNORECASE if rule.ignore_case else 0
        try:
            return re.search(pattern, input_text, flags) is not None
        except re.error:
            return False
    return False


def _match_spec_id_for_row(rules: list[SpecRule], row: StgAmzStdRow) -> int | None:
    for field_name in ("models", "title", "sku"):
        value = getattr(row, field_name, None)
        text = (value or "").strip()
        if not text:
            continue
        for rule in rules:
            if _is_rule_matched(rule, text):
                return rule.spec_id
    return None


def _accessible_store_ids(db: Session, user_id: int, roles: list[str]) -> set[int] | None:
    if "ADMIN" in roles:
        return None
    ids = db.scalars(
        select(StoreUser.store_id)
        .where(StoreUser.user_id == user_id)
        .where(StoreUser.status == "ENABLED")
    ).all()
    return set(ids)


def create_import_file(
    db: Session,
    *,
    filename: str,
    content_type: str | None,
    content: bytes,
    uploaded_by: int,
    max_file_size: int,
) -> ImportFile:
    if not filename:
        raise ImportValidationError("file name is required")
    if not content:
        raise ImportValidationError("file is empty")
    if len(content) > max_file_size:
        raise ImportValidationError("file size exceeds limit")

    parts = filename.rsplit(".", 1)
    if len(parts) != 2:
        raise ImportValidationError("unsupported file type, only xlsx/csv allowed")
    file_ext = parts[1].lower()
    if file_ext not in ALLOWED_FILE_EXTENSIONS:
        raise ImportValidationError("unsupported file type, only xlsx/csv allowed")

    file_hash = hashlib.sha256(content).hexdigest()
    item = ImportFile(
        file_name=filename,
        file_ext=file_ext,
        file_size=len(content),
        file_hash=file_hash,
        mime_type=content_type,
        storage_type="DB",
        storage_path=None,
        file_binary=content,
        uploaded_by=uploaded_by,
    )
    db.add(item)
    try:
        db.commit()
    except (DataError, StatementError) as exc:
        db.rollback()
        raise ImportValidationError(f"invalid file payload: {getattr(exc, 'orig', exc)}")
    except SQLAlchemyError as exc:
        db.rollback()
        raise ImportValidationError(f"failed to save file: {getattr(exc, 'orig', exc)}")
    db.refresh(item)
    return item


def create_import_batch(
    db: Session,
    payload: dict[str, Any],
    uploaded_by: int,
    user_id: int,
    roles: list[str],
) -> ImportBatch:
    file_id = payload["file_id"]
    store_id = payload["store_id"]
    period_month: date = payload["period_month"]

    file_item = db.scalar(select(ImportFile).where(ImportFile.id == file_id))
    if file_item is None:
        raise ImportValidationError("file not found")

    store_item = db.scalar(select(Store.id).where(Store.id == store_id))
    if store_item is None:
        raise ImportValidationError("store not found")

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    if allowed_store_ids is not None and store_id not in allowed_store_ids:
        raise ImportForbiddenError("forbidden")

    if period_month.day != 1:
        raise ImportValidationError("period_month must be first day of month")

    batch = ImportBatch(
        file_id=file_id,
        store_id=store_id,
        report_type=payload["report_type"],
        period_month=period_month,
        status="CREATED",
        uploaded_by=uploaded_by,
    )
    db.add(batch)
    db.flush()
    batch.status = "FILE_SAVED"
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise ImportValidationError(f"failed to create batch: {getattr(exc, 'orig', exc)}")
    db.refresh(batch)
    return batch


def list_import_batches(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    filters: dict[str, Any],
) -> tuple[list[ImportBatch], int]:
    stmt = select(ImportBatch)
    count_stmt = select(func.count(ImportBatch.id))

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    if allowed_store_ids is not None:
        if not allowed_store_ids:
            return [], 0
        stmt = stmt.where(ImportBatch.store_id.in_(allowed_store_ids))
        count_stmt = count_stmt.where(ImportBatch.store_id.in_(allowed_store_ids))

    if filters.get("store_id") is not None:
        stmt = stmt.where(ImportBatch.store_id == filters["store_id"])
        count_stmt = count_stmt.where(ImportBatch.store_id == filters["store_id"])
    if filters.get("report_type"):
        stmt = stmt.where(ImportBatch.report_type == filters["report_type"])
        count_stmt = count_stmt.where(ImportBatch.report_type == filters["report_type"])
    if filters.get("period_month") is not None:
        stmt = stmt.where(ImportBatch.period_month == filters["period_month"])
        count_stmt = count_stmt.where(ImportBatch.period_month == filters["period_month"])
    if filters.get("status"):
        status = str(filters["status"]).upper()
        if status not in VALID_BATCH_STATUS:
            raise ImportValidationError("invalid status")
        stmt = stmt.where(ImportBatch.status == status)
        count_stmt = count_stmt.where(ImportBatch.status == status)
    include_deleted = bool(filters.get("include_deleted"))
    if not include_deleted:
        stmt = stmt.where(ImportBatch.status != "DELETED")
        count_stmt = count_stmt.where(ImportBatch.status != "DELETED")

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(ImportBatch.id.desc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def get_import_batch_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> ImportBatch:
    batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
    if batch is None:
        raise ImportNotFoundError("import batch not found")

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    if allowed_store_ids is not None and batch.store_id not in allowed_store_ids:
        raise ImportForbiddenError("forbidden")
    return batch


def delete_import_batch(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> None:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    was_active = False
    restored_batch_id: int | None = None
    restored_product_rows = 0
    restored_store_rows = 0
    deleted_product_rows = 0
    deleted_store_rows = 0
    deleted_auto_create_rows = 0
    deleted_stg_rows = 0
    deleted_raw_rows = 0
    deleted_raw_cells = 0
    deleted_sheet_rows = 0

    try:
        allowed_delete_status = {"SUCCESS", "FAILED", "COVERED", "STANDARDIZED"}
        lock_result = db.execute(
            update(ImportBatch)
            .where(ImportBatch.id == batch.id)
            .where(ImportBatch.status.in_(allowed_delete_status))
            .values(status="DELETING", error_message=None)
        )
        if (lock_result.rowcount or 0) == 0:
            current = db.scalar(select(ImportBatch.status).where(ImportBatch.id == batch.id))
            if current == "DELETED":
                raise ImportValidationError("batch already deleted")
            if current == "DELETING":
                raise ImportValidationError("batch is deleting")
            raise ImportValidationError("batch status cannot be deleted, only SUCCESS/FAILED/COVERED/STANDARDIZED")
        db.flush()

        deleted_stg_rows = (
            db.query(StgAmzStdRow)
            .filter(StgAmzStdRow.batch_id == batch.id)
            .delete(synchronize_session=False)
        )
        row_ids = list(
            db.scalars(
                select(RawSourceRow.id).where(RawSourceRow.batch_id == batch.id)
            ).all()
        )
        if row_ids:
            deleted_raw_cells = (
                db.query(RawSourceCell)
                .filter(RawSourceCell.row_id.in_(row_ids))
                .delete(synchronize_session=False)
            )
        deleted_raw_rows = (
            db.query(RawSourceRow)
            .filter(RawSourceRow.batch_id == batch.id)
            .delete(synchronize_session=False)
        )
        deleted_sheet_rows = (
            db.query(ImportSheet)
            .filter(ImportSheet.batch_id == batch.id)
            .delete(synchronize_session=False)
        )

        deleted_auto_create_rows = db.execute(
            delete(ImportBatchAutoListingResult).where(
                ImportBatchAutoListingResult.batch_id == batch.id
            )
        ).rowcount or 0

        was_active = bool(
            db.scalar(
                select(func.count(FactProductMonth.id))
                .where(FactProductMonth.batch_id == batch.id)
                .where(FactProductMonth.is_active == 1)
                .where(FactProductMonth.is_deleted == 0)
            )
            or 0
        ) or bool(
            db.scalar(
                select(func.count(FactStoreMonth.id))
                .where(FactStoreMonth.batch_id == batch.id)
                .where(FactStoreMonth.is_active == 1)
                .where(FactStoreMonth.is_deleted == 0)
            )
            or 0
        )

        deleted_product_rows = db.execute(
            delete(FactProductMonth).where(FactProductMonth.batch_id == batch.id)
        ).rowcount or 0
        deleted_store_rows = db.execute(
            delete(FactStoreMonth).where(FactStoreMonth.batch_id == batch.id)
        ).rowcount or 0

        if was_active:
            restore_candidate = None
            candidates = list(
                db.scalars(
                    select(ImportBatch)
                    .where(ImportBatch.store_id == batch.store_id)
                    .where(ImportBatch.period_month == batch.period_month)
                    .where(ImportBatch.report_type == batch.report_type)
                    .where(ImportBatch.id != batch.id)
                    .where(ImportBatch.status.in_(["SUCCESS", "COVERED"]))
                    .order_by(ImportBatch.id.desc())
                ).all()
            )
            for candidate in candidates:
                has_product = bool(
                    db.scalar(
                        select(func.count(FactProductMonth.id))
                        .where(FactProductMonth.batch_id == candidate.id)
                        .where(FactProductMonth.is_deleted == 0)
                    )
                    or 0
                )
                has_store = bool(
                    db.scalar(
                        select(func.count(FactStoreMonth.id))
                        .where(FactStoreMonth.batch_id == candidate.id)
                        .where(FactStoreMonth.is_deleted == 0)
                    )
                    or 0
                )
                if has_product or has_store:
                    restore_candidate = candidate
                    break
            if restore_candidate is not None:
                restored_batch_id = restore_candidate.id
                restore_candidate.status = "SUCCESS"
                restored_product_rows = db.execute(
                    update(FactProductMonth)
                    .where(FactProductMonth.batch_id == restore_candidate.id)
                    .where(FactProductMonth.is_deleted == 0)
                    .values(is_active=1)
                ).rowcount or 0
                restored_store_rows = db.execute(
                    update(FactStoreMonth)
                    .where(FactStoreMonth.batch_id == restore_candidate.id)
                    .where(FactStoreMonth.is_deleted == 0)
                    .values(is_active=1)
                ).rowcount or 0

        batch.status = "DELETED"
        batch.previous_active_batch_id = restored_batch_id
        db.add(
            AuditLog(
                user_id=user_id,
                action_type="BATCH_DELETE_ROLLBACK",
                biz_type="IMPORT_BATCH",
                biz_id=batch.id,
                request_data=json.dumps(
                    {"batch_id": batch.id},
                    ensure_ascii=False,
                ),
                result_data=json.dumps(
                    {
                        "was_active": was_active,
                        "restored_batch_id": restored_batch_id,
                        "deleted_stg_rows": deleted_stg_rows,
                        "deleted_raw_rows": deleted_raw_rows,
                        "deleted_raw_cells": deleted_raw_cells,
                        "deleted_sheet_rows": deleted_sheet_rows,
                        "deleted_auto_create_rows": deleted_auto_create_rows,
                        "deleted_product_rows": deleted_product_rows,
                        "deleted_store_rows": deleted_store_rows,
                        "restored_product_rows": restored_product_rows,
                        "restored_store_rows": restored_store_rows,
                    },
                    ensure_ascii=False,
                ),
            )
        )
        db.commit()
        db.refresh(batch)
    except SQLAlchemyError as exc:
        db.rollback()
        raise ImportExecutionError(str(exc)[:1000] or "failed to delete import batch")


def _decode_csv_bytes(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ImportValidationError("unsupported csv encoding")


def _normalize_cell_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value).strip()


def _is_numeric_like(value: str) -> bool:
    if not value:
        return False
    cleaned = value.replace(",", "").replace("$", "").replace("%", "")
    cleaned = cleaned.replace("(", "-").replace(")", "")
    return bool(re.fullmatch(r"[-+]?\d+(\.\d+)?", cleaned))


def _is_header_candidate(row_values: list[str]) -> bool:
    non_empty = [v for v in row_values if v]
    if not non_empty:
        return False
    numeric_count = sum(1 for v in non_empty if _is_numeric_like(v))
    numeric_ratio = numeric_count / len(non_empty)
    alpha_like = any(re.search(r"[A-Za-z\u4e00-\u9fff]", v) for v in non_empty)
    return numeric_ratio < 0.4 and alpha_like


def _detect_header_row_count(rows: list[list[str]]) -> int:
    if not rows:
        return 0
    if len(rows) >= 2 and _is_header_candidate(rows[0]) and _is_header_candidate(rows[1]):
        return 2
    if _is_header_candidate(rows[0]):
        return 1
    return 0


def _build_header_paths(rows: list[list[str]], header_row_count: int, total_cols: int) -> list[str]:
    paths: list[str] = []
    for col_idx in range(total_cols):
        parts: list[str] = []
        for row_idx in range(header_row_count):
            if row_idx < len(rows) and col_idx < len(rows[row_idx]):
                value = rows[row_idx][col_idx].strip()
                if value:
                    parts.append(value)
        if parts:
            paths.append("/".join(parts))
        else:
            paths.append(f"COL_{col_idx + 1}")
    return paths


def _classify_row_type(row_no: int, header_row_count: int, row_values: list[str]) -> str:
    if header_row_count > 0 and row_no <= header_row_count:
        return "HEADER"
    non_empty = [v for v in row_values if v]
    if not non_empty:
        return "UNKNOWN"
    first_col = (row_values[0].strip() if row_values else "").upper()
    if first_col and re.fullmatch(r"[A-Z0-9]{10}", first_col):
        return "DETAIL"
    if first_col in {"总计", "合计", "汇总", "TOTAL", "SUM"}:
        return "SUMMARY"
    merged = " ".join(non_empty).lower()
    if any(keyword in merged for keyword in SUMMARY_KEYWORDS):
        return "SUMMARY"
    return "DETAIL"


def _detect_cell_type(value: Any) -> str:
    if value is None or value == "":
        return "EMPTY"
    if isinstance(value, bool):
        return "BOOLEAN"
    if isinstance(value, (int, float, Decimal)):
        return "NUMERIC"
    if isinstance(value, (date, datetime)):
        return "DATE"
    if isinstance(value, str):
        return "TEXT"
    return "UNKNOWN"


def _parse_xlsx(content: bytes) -> list[dict[str, Any]]:
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="Workbook contains no default style, apply openpyxl's default",
            category=UserWarning,
        )
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=False)
    parsed_sheets: list[dict[str, Any]] = []
    for sheet_no, worksheet in enumerate(workbook.worksheets, start=1):
        raw_rows: list[list[Any]] = [list(row) for row in worksheet.iter_rows(values_only=True)]
        total_rows = len(raw_rows)
        total_cols = max((len(row) for row in raw_rows), default=0)
        # Some exported xlsx files contain an incorrect dimension (e.g. A1:A1).
        # In read_only mode, openpyxl trusts that dimension and may only yield 1x1.
        # Reset dimensions and re-iterate to read the real used range.
        if total_rows <= 1 and total_cols <= 1:
            try:
                worksheet.reset_dimensions()
                retry_rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
                retry_total_rows = len(retry_rows)
                retry_total_cols = max((len(row) for row in retry_rows), default=0)
                if retry_total_rows > total_rows or retry_total_cols > total_cols:
                    raw_rows = retry_rows
                    total_rows = retry_total_rows
                    total_cols = retry_total_cols
            except Exception:
                pass
        text_rows = [[_normalize_cell_text(cell) for cell in row] for row in raw_rows]
        header_row_count = _detect_header_row_count(text_rows)
        header_paths = _build_header_paths(text_rows, header_row_count, total_cols)
        data_start_row_no = header_row_count + 1 if total_rows > 0 else 1

        sheet_rows: list[dict[str, Any]] = []
        for idx in range(total_rows):
            row_no = idx + 1
            row_values = text_rows[idx]
            row_type = _classify_row_type(row_no, header_row_count, row_values)
            cells: list[dict[str, Any]] = []
            original_row = raw_rows[idx]
            for col_idx in range(total_cols):
                value = original_row[col_idx] if col_idx < len(original_row) else None
                text_value = row_values[col_idx] if col_idx < len(row_values) else ""
                cell_type = _detect_cell_type(value)
                cell_numeric = None
                if cell_type == "NUMERIC":
                    try:
                        cell_numeric = Decimal(str(value)).quantize(Decimal("0.001"))
                    except Exception:
                        cell_numeric = None
                cell_date = None
                if isinstance(value, datetime):
                    cell_date = value.date()
                elif isinstance(value, date):
                    cell_date = value

                original_header = None
                if header_row_count > 0 and col_idx < len(text_rows[0]):
                    original_header = text_rows[0][col_idx] or None

                cells.append(
                    {
                        "col_index": col_idx + 1,
                        "header_path": header_paths[col_idx] if col_idx < len(header_paths) else None,
                        "original_header": original_header,
                        "cell_type": cell_type,
                        "cell_text": text_value or None,
                        "cell_numeric": cell_numeric,
                        "cell_date": cell_date,
                    }
                )

            raw_map = {str(cell["col_index"]): (cell["cell_text"] or "") for cell in cells}
            sheet_rows.append(
                {
                    "row_no": row_no,
                    "row_type": row_type,
                    "raw_json": json.dumps(raw_map, ensure_ascii=False),
                    "raw_text": " | ".join(v for v in raw_map.values() if v) or None,
                    "cells": cells,
                }
            )

        parsed_sheets.append(
            {
                "sheet_no": sheet_no,
                "sheet_name": worksheet.title,
                "header_row_count": header_row_count,
                "data_start_row_no": data_start_row_no,
                "total_rows": total_rows,
                "total_cols": total_cols,
                "rows": sheet_rows,
            }
        )
    return parsed_sheets


def _parse_csv(content: bytes, filename: str) -> list[dict[str, Any]]:
    text = _decode_csv_bytes(content)
    sample = text[:4096]
    delimiter = ","
    raw_rows: list[list[str]] = []
    candidates = [",", ";", "\t", "|", "，"]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters="".join(candidates))
        delimiter = dialect.delimiter
    except Exception:
        delimiter = "\t" if "\t" in sample else ","

    def _read_rows(delim: str) -> list[list[str]]:
        return [row for row in csv.reader(io.StringIO(text), delimiter=delim)]

    raw_rows = _read_rows(delimiter)
    # Fallback: if parsed as single-column but lines clearly contain separators, retry and pick widest split.
    if raw_rows and max((len(row) for row in raw_rows), default=0) <= 1:
        best_rows = raw_rows
        best_width = 1
        for delim in candidates:
            trial_rows = _read_rows(delim)
            width = max((len(row) for row in trial_rows), default=0)
            if width > best_width:
                best_rows = trial_rows
                best_width = width
        raw_rows = best_rows

    total_rows = len(raw_rows)
    total_cols = max((len(row) for row in raw_rows), default=0)
    text_rows = [[_normalize_cell_text(cell) for cell in row] for row in raw_rows]
    header_row_count = _detect_header_row_count(text_rows)
    header_paths = _build_header_paths(text_rows, header_row_count, total_cols)
    data_start_row_no = header_row_count + 1 if total_rows > 0 else 1

    sheet_rows: list[dict[str, Any]] = []
    for idx in range(total_rows):
        row_no = idx + 1
        row_values = text_rows[idx]
        row_type = _classify_row_type(row_no, header_row_count, row_values)
        cells: list[dict[str, Any]] = []
        current_row = raw_rows[idx]
        for col_idx in range(total_cols):
            value = current_row[col_idx] if col_idx < len(current_row) else ""
            cell_type = "NUMERIC" if _is_numeric_like(value.strip()) else ("EMPTY" if not value.strip() else "TEXT")
            cell_numeric = None
            if cell_type == "NUMERIC":
                cleaned = value.replace(",", "").replace("$", "").replace("%", "")
                cleaned = cleaned.replace("(", "-").replace(")", "")
                try:
                    cell_numeric = Decimal(cleaned).quantize(Decimal("0.001"))
                except Exception:
                    cell_numeric = None
                    cell_type = "TEXT"

            original_header = None
            if header_row_count > 0 and col_idx < len(text_rows[0]):
                original_header = text_rows[0][col_idx] or None

            cells.append(
                {
                    "col_index": col_idx + 1,
                    "header_path": header_paths[col_idx] if col_idx < len(header_paths) else None,
                    "original_header": original_header,
                    "cell_type": cell_type,
                    "cell_text": (value.strip() or None),
                    "cell_numeric": cell_numeric,
                    "cell_date": None,
                }
            )

        raw_map = {str(cell["col_index"]): (cell["cell_text"] or "") for cell in cells}
        sheet_rows.append(
            {
                "row_no": row_no,
                "row_type": row_type,
                "raw_json": json.dumps(raw_map, ensure_ascii=False),
                "raw_text": " | ".join(v for v in raw_map.values() if v) or None,
                "cells": cells,
            }
        )

    return [
        {
            "sheet_no": 1,
            "sheet_name": filename,
            "header_row_count": header_row_count,
            "data_start_row_no": data_start_row_no,
            "total_rows": total_rows,
            "total_cols": total_cols,
            "rows": sheet_rows,
        }
    ]


def _parse_file(file_item: ImportFile) -> list[dict[str, Any]]:
    content = file_item.file_binary or b""
    if not content:
        raise ImportValidationError("file content is empty")
    if file_item.file_ext == "xlsx":
        return _parse_xlsx(content)
    if file_item.file_ext == "csv":
        return _parse_csv(content, file_item.file_name)
    raise ImportValidationError("unsupported file type")


def _clear_raw_data_for_batch(db: Session, batch_id: int) -> None:
    row_ids = list(
        db.scalars(
            select(RawSourceRow.id).where(RawSourceRow.batch_id == batch_id)
        ).all()
    )
    if row_ids:
        db.query(RawSourceCell).filter(RawSourceCell.row_id.in_(row_ids)).delete(synchronize_session=False)
    db.query(RawSourceRow).filter(RawSourceRow.batch_id == batch_id).delete(synchronize_session=False)
    db.query(ImportSheet).filter(ImportSheet.batch_id == batch_id).delete(synchronize_session=False)


def parse_raw_and_persist(db: Session, *, batch_id: int, user_id: int, roles: list[str]) -> ImportBatch:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    file_item = db.scalar(select(ImportFile).where(ImportFile.id == batch.file_id))
    if file_item is None:
        raise ImportValidationError("file not found")

    lock_result = db.execute(
        update(ImportBatch)
        .where(ImportBatch.id == batch.id)
        .where(ImportBatch.status != "PARSING")
        .values(status="PARSING", error_message=None)
    )
    if lock_result.rowcount == 0:
        raise ImportValidationError("batch is parsing")
    db.commit()

    try:
        parsed_sheets = _parse_file(file_item)

        _clear_raw_data_for_batch(db, batch.id)
        total_rows = 0

        for sheet_data in parsed_sheets:
            sheet = ImportSheet(
                batch_id=batch.id,
                sheet_no=sheet_data["sheet_no"],
                sheet_name=sheet_data["sheet_name"],
                header_row_count=sheet_data["header_row_count"],
                data_start_row_no=sheet_data["data_start_row_no"],
                total_rows=sheet_data["total_rows"],
                total_cols=sheet_data["total_cols"],
            )
            db.add(sheet)
            db.flush()
            total_rows += int(sheet_data["total_rows"])

            for row_data in sheet_data["rows"]:
                raw_row = RawSourceRow(
                    batch_id=batch.id,
                    sheet_id=sheet.id,
                    row_no=row_data["row_no"],
                    row_type=row_data["row_type"],
                    raw_json=row_data["raw_json"],
                    raw_text=row_data["raw_text"],
                )
                db.add(raw_row)
                db.flush()

                for cell_data in row_data["cells"]:
                    raw_cell = RawSourceCell(
                        row_id=raw_row.id,
                        col_index=cell_data["col_index"],
                        header_path=cell_data["header_path"],
                        original_header=cell_data["original_header"],
                        cell_type=cell_data["cell_type"],
                        cell_text=cell_data["cell_text"],
                        cell_numeric=cell_data["cell_numeric"],
                        cell_date=cell_data["cell_date"],
                    )
                    db.add(raw_cell)

        batch.status = "RAW_SAVED"
        batch.error_message = None
        batch.total_rows = total_rows
        batch.success_rows = 0
        batch.failed_rows = 0
        batch.unmatched_spec_rows = 0
        batch.unmapped_column_count = 0
        batch.abnormal_amount_rows = 0
        db.commit()
        db.refresh(batch)
        return batch
    except Exception as exc:
        db.rollback()
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
        if batch is None:
            raise
        batch.status = "FAILED"
        batch.error_message = str(exc)[:1000]
        db.commit()
        db.refresh(batch)
        return batch


def _normalize_header_text(value: str | None) -> str:
    if not value:
        return ""
    lowered = str(value).strip().lower()
    lowered = re.sub(r"[\s_/\\\-()（）:：%]+", "", lowered)
    return lowered


def _find_field_value(raw_map: dict[str, str], header_map: dict[str, str], field: str) -> str | None:
    fixed_index_map: dict[str, tuple[int, ...]] = {
        "inventory": (234,),
        "inventory_disposal": (319,),
        "inventory_remove": (311,),
        "inventory_clearance": (327,),
        "aged_inv_surcharge_total": (248,),
        "aged_inv_charged_qty": (250,),
        "storage_util_surcharge_total": (240,),
        "storage_util_charged_qty": (242,),
        "sponsored_prod_charged_qty": (374,),
        "marketing_fee": (360,),
        "ad_fee": (366,),
        "refund_rate": (19,),
    }
    strict_fixed_fields = {
        "inventory",
        "inventory_disposal",
        "inventory_remove",
        "inventory_clearance",
        "aged_inv_surcharge_total",
        "aged_inv_charged_qty",
        "storage_util_surcharge_total",
        "storage_util_charged_qty",
        "sponsored_prod_charged_qty",
        "marketing_fee",
        "ad_fee",
        "refund_rate",
    }
    if field in fixed_index_map:
        for col_idx in fixed_index_map[field]:
            value = raw_map.get(str(col_idx))
            if value is not None and str(value).strip() != "":
                return str(value).strip()
        if field in strict_fixed_fields:
            return None

    def _first_match_by_keywords(include_keywords: tuple[str, ...], exclude_keywords: tuple[str, ...] = ()) -> str | None:
        normalized_include = tuple(_normalize_header_text(item) for item in include_keywords if item)
        normalized_exclude = tuple(_normalize_header_text(item) for item in exclude_keywords if item)
        if not normalized_include:
            return None
        for col, header in header_map.items():
            normalized_header = _normalize_header_text(header)
            if not normalized_header:
                continue
            if all(keyword in normalized_header for keyword in normalized_include) and not any(
                keyword in normalized_header for keyword in normalized_exclude
            ):
                value = raw_map.get(col)
                if value is not None and str(value).strip() != "":
                    return str(value).strip()
        return None

    field_strategy = {
        "title": [(("商品名称",), ())],
        "gmv": [
            (("净销售额", "收入"), ("变化",)),
            (("总销售额", "收入"), ("变化",)),
            (("销售总额", "收入"), ("变化",)),
        ],
        "payment": [(("净收入", "总计"), ("变化",))],
        "payment_rate": [(("净收入", "销售百分比"), ("变化",))],
        "cost_platforms": [(("销售费用", "总计"), ("变化",))],
        "sales_num": [(("售出的商品总数",), ()), (("已收费商品数量",), ())],
        "sales_net": [(("已售商品净数量",), ())],
        "sales_refund": [(("退款商品数量",), ())],
        "fba_fee": [(("亚马逊物流配送费用", "总计"), ("变化",)), (("亚马逊物流基础配送费用", "总计"), ("变化",))],
        "amz_fee": [(("销售佣金", "总计"), ("变化",))],
        "marketing_fee": [(("销售广告成本", "总计"), ("变化",))],
        "ad_fee": [(("商品推广费用", "总计"), ("变化",))],
        "warehouse_fee_monthly": [(("月度仓储费", "总计"), ("变化",))],
        "asin_product": [(("所售商品成本", "总计"), ("变化",))],
        "asin_intl_fee": [(("配送运输费用", "总计"), ("变化",)), (("运费", "总计"), ("变化",))],
        "refund_rate": [(("退货率",), ())],
        "inventory": [
            (("已收费商品数量", "226"), ()),
            (("inventory", "226"), ()),
        ],
        "inventory_disposal": [
            (("已收费商品数量", "327"), ()),
            (("inventory", "327"), ()),
        ],
    }
    for include_keywords, exclude_keywords in field_strategy.get(field, []):
        matched = _first_match_by_keywords(include_keywords, exclude_keywords)
        if matched is not None:
            return matched

    if field in {"inventory", "inventory_disposal"}:
        generic_tokens = {
            _normalize_header_text("每件商品"),
            _normalize_header_text("已收费商品数量"),
            _normalize_header_text("已售商品净数量"),
            _normalize_header_text("与上一周期相比的变化"),
            _normalize_header_text("销售百分比（收入）"),
            _normalize_header_text("销售总额（收入）与上一周期相比的变化"),
            _normalize_header_text("已应用费用优惠"),
            _normalize_header_text("费用需要缴纳的税费"),
            _normalize_header_text("总计"),
        }

        parsed_headers: list[tuple[int, str, str]] = []
        for col, header in header_map.items():
            try:
                col_idx = int(col)
            except Exception:
                continue
            normalized_header = _normalize_header_text(header)
            parsed_headers.append((col_idx, col, normalized_header))
        parsed_headers.sort(key=lambda item: item[0])

        current_group = ""
        group_by_col: dict[str, str] = {}
        for _, col, normalized_header in parsed_headers:
            if normalized_header and not normalized_header.startswith("col") and normalized_header not in generic_tokens:
                current_group = normalized_header
            group_by_col[col] = current_group

        charged_token = _normalize_header_text("已收费商品数量")
        inventory_group_tokens = {
            _normalize_header_text("226"),
            _normalize_header_text("inventory"),
            _normalize_header_text("亚马逊物流基础配送费用"),
            _normalize_header_text("亚马逊物流配送费用"),
            _normalize_header_text("fba"),
            _normalize_header_text("fulfillment"),
        }
        disposal_group_tokens = {
            _normalize_header_text("327"),
            _normalize_header_text("销毁"),
            _normalize_header_text("disposal"),
            _normalize_header_text("remove"),
            _normalize_header_text("removal"),
        }

        for _, col, normalized_header in parsed_headers:
            if charged_token not in normalized_header:
                continue
            value = raw_map.get(col)
            if value is None or str(value).strip() == "":
                continue
            group = group_by_col.get(col, "")
            if field == "inventory" and any(token and token in group for token in inventory_group_tokens):
                return str(value).strip()
            if field == "inventory_disposal" and any(token and token in group for token in disposal_group_tokens):
                return str(value).strip()

    targets = STANDARD_FIELDS.get(field, set())
    if not targets:
        return None
    normalized_targets = {_normalize_header_text(item) for item in targets}
    for col, header in header_map.items():
        normalized_header = _normalize_header_text(header)
        normalized_segments = {_normalize_header_text(item) for item in str(header).split("/")}
        matched = normalized_header in normalized_targets or bool(normalized_segments & normalized_targets)
        if matched:
            value = raw_map.get(col)
            if value is not None and str(value).strip() != "":
                return str(value).strip()
    if field == "payment_rate":
        for col, header in header_map.items():
            normalized = _normalize_header_text(header)
            if any(token in normalized for token in {"paymentrate", "netproceedsrate", "回款率", "到账率", "净收入率"}):
                value = raw_map.get(col)
                if value is not None and str(value).strip() != "":
                    return str(value).strip()
    if field == "refund_rate":
        for col, header in header_map.items():
            normalized = _normalize_header_text(header)
            if any(token in normalized for token in {"refundrate", "returnrate", "退款率", "退货率"}):
                value = raw_map.get(col)
                if value is not None and str(value).strip() != "":
                    return str(value).strip()
    return None


def _parse_decimal_value(value: str | None) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    text = text.replace(" ", "")
    text = text.replace("￥", "").replace("$", "").replace("€", "").replace("£", "")
    text = text.replace("%", "")
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text and "." not in text:
        if re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+", text):
            text = text.replace(",", "")
        elif re.fullmatch(r"[-+]?\d+,\d+", text):
            text = text.replace(",", ".")
        else:
            text = text.replace(",", "")
    parsed = Decimal(text)
    if negative:
        parsed = -parsed
    return parsed.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _parse_percent_value(value: str | None) -> Decimal | None:
    if value is None:
        return None
    raw = str(value).strip()
    if raw == "":
        return None
    decimal_value = _parse_decimal_value(raw)
    if decimal_value is None:
        return None
    if "%" in raw or decimal_value > Decimal("1"):
        decimal_value = decimal_value / Decimal("100")
    if decimal_value < Decimal("0"):
        decimal_value = Decimal("0")
    if decimal_value > Decimal("1"):
        decimal_value = Decimal("1")
    return decimal_value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _parse_date_month(value: str | None, default_month: date) -> date:
    if not value:
        return default_month
    text = str(value).strip()
    patterns = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%Y-%m",
        "%Y/%m",
        "%Y.%m",
    ]
    for pattern in patterns:
        try:
            parsed = datetime.strptime(text, pattern).date()
            return parsed.replace(day=1)
        except ValueError:
            continue
    m = re.match(r"^(\d{4})[^\d]?(\d{1,2})", text)
    if m:
        return date(int(m.group(1)), int(m.group(2)), 1)
    return default_month


def _load_row_headers_for_rows(db: Session, row_ids: list[int]) -> dict[int, dict[str, str]]:
    if not row_ids:
        return {}
    mapping: dict[int, dict[str, str]] = {row_id: {} for row_id in row_ids}
    cells = list(
        db.scalars(
            select(RawSourceCell)
            .where(RawSourceCell.row_id.in_(row_ids))
            .order_by(RawSourceCell.row_id.asc(), RawSourceCell.col_index.asc())
        ).all()
    )
    for cell in cells:
        row_headers = mapping.setdefault(cell.row_id, {})
        row_headers[str(cell.col_index)] = (cell.header_path or cell.original_header or "").strip()
    return mapping


def _clear_stg_rows_for_batch(db: Session, batch_id: int) -> None:
    db.query(StgAmzStdRow).filter(StgAmzStdRow.batch_id == batch_id).delete(synchronize_session=False)


def standardize_raw_to_stg(db: Session, *, batch_id: int, user_id: int, roles: list[str]) -> ImportBatch:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    if batch.status == "STANDARDIZING":
        lock_deadline = datetime.utcnow() - timedelta(minutes=STANDARDIZING_LOCK_MINUTES)
        if batch.updated_at and batch.updated_at > lock_deadline:
            existing_stg_rows = int(
                db.scalar(
                    select(func.count(StgAmzStdRow.id))
                    .where(StgAmzStdRow.batch_id == batch.id)
                )
                or 0
            )
            if existing_stg_rows > 0:
                success_rows = int(
                    db.scalar(
                        select(func.count(StgAmzStdRow.id))
                        .where(StgAmzStdRow.batch_id == batch.id)
                        .where(StgAmzStdRow.parse_status == "SUCCESS")
                    )
                    or 0
                )
                failed_rows = int(
                    db.scalar(
                        select(func.count(StgAmzStdRow.id))
                        .where(StgAmzStdRow.batch_id == batch.id)
                        .where(StgAmzStdRow.parse_status == "FAILED")
                    )
                    or 0
                )
                db.execute(
                    update(ImportBatch)
                    .where(ImportBatch.id == batch.id)
                    .values(
                        status="STANDARDIZED",
                        success_rows=success_rows,
                        failed_rows=failed_rows,
                        error_message=None,
                    )
                )
                try:
                    db.commit()
                except OperationalError:
                    db.rollback()
                latest_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch.id))
                if latest_batch is None:
                    raise ImportValidationError("batch not found")
                return latest_batch
            raise ImportValidationError("batch is standardizing")
    lock_result = db.execute(update(ImportBatch).where(ImportBatch.id == batch.id).values(status="STANDARDIZING", error_message=None))
    if lock_result.rowcount == 0:
        raise ImportValidationError("batch update failed")
    db.commit()

    try:
        _clear_stg_rows_for_batch(db, batch.id)
        rows = list(
            db.scalars(
                select(RawSourceRow)
                .where(RawSourceRow.batch_id == batch.id)
                .where(RawSourceRow.row_type == "DETAIL")
                .order_by(RawSourceRow.sheet_id.asc(), RawSourceRow.row_no.asc())
            ).all()
        )
        header_map_by_row = _load_row_headers_for_rows(db, [item.id for item in rows])

        success_rows = 0
        failed_rows = 0
        for raw_row in rows:
            parse_status = "SUCCESS"
            parse_error = None
            try:
                raw_map = json.loads(raw_row.raw_json or "{}")
                if not isinstance(raw_map, dict):
                    raise ValueError("raw json is not object")
                header_map = header_map_by_row.get(raw_row.id, {})

                asin = _find_field_value(raw_map, header_map, "asin")
                sku = _find_field_value(raw_map, header_map, "sku")
                date_m = _parse_date_month(_find_field_value(raw_map, header_map, "date_m"), batch.period_month)
                gmv = _parse_decimal_value(_find_field_value(raw_map, header_map, "gmv"))
                payment = _parse_decimal_value(_find_field_value(raw_map, header_map, "payment"))
                payment_rate = _parse_percent_value(_find_field_value(raw_map, header_map, "payment_rate"))
                cost_platforms = _parse_decimal_value(_find_field_value(raw_map, header_map, "cost_platforms"))
                sales_num = _parse_decimal_value(_find_field_value(raw_map, header_map, "sales_num"))
                sales_net = _parse_decimal_value(_find_field_value(raw_map, header_map, "sales_net"))
                sales_refund = _parse_decimal_value(_find_field_value(raw_map, header_map, "sales_refund"))
                fba_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "fba_fee"))
                amz_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "amz_fee"))
                marketing_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "marketing_fee"))
                ad_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "ad_fee"))
                coupon_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "coupon_fee"))
                refund_man_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "refund_man_fee"))
                refund_op_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "refund_op_fee"))
                warehouse_fee_monthly = _parse_decimal_value(_find_field_value(raw_map, header_map, "warehouse_fee_monthly"))
                disposal_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "disposal_fee"))
                remove_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "remove_fee"))
                inventory = _parse_decimal_value(_find_field_value(raw_map, header_map, "inventory"))
                inventory_clearance = _parse_decimal_value(_find_field_value(raw_map, header_map, "inventory_clearance"))
                inventory_disposal = _parse_decimal_value(_find_field_value(raw_map, header_map, "inventory_disposal"))
                inventory_remove = _parse_decimal_value(_find_field_value(raw_map, header_map, "inventory_remove"))
                aged_inv_surcharge_total = _parse_decimal_value(_find_field_value(raw_map, header_map, "aged_inv_surcharge_total"))
                aged_inv_charged_qty = _parse_decimal_value(_find_field_value(raw_map, header_map, "aged_inv_charged_qty"))
                storage_util_surcharge_total = _parse_decimal_value(_find_field_value(raw_map, header_map, "storage_util_surcharge_total"))
                storage_util_charged_qty = _parse_decimal_value(_find_field_value(raw_map, header_map, "storage_util_charged_qty"))
                sponsored_prod_charged_qty = _parse_decimal_value(_find_field_value(raw_map, header_map, "sponsored_prod_charged_qty"))
                asin_product = _parse_decimal_value(_find_field_value(raw_map, header_map, "asin_product"))
                asin_intl_fee = _parse_decimal_value(_find_field_value(raw_map, header_map, "asin_intl_fee"))
                refund_rate = _parse_percent_value(_find_field_value(raw_map, header_map, "refund_rate"))

                if payment_rate is None and gmv is not None and payment is not None and gmv != Decimal("0"):
                    payment_rate = (payment / gmv).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
                if cost_platforms is None and gmv is not None and payment is not None:
                    cost_platforms = (gmv - payment).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                if sales_num is None:
                    sales_num = Decimal("0.000")
                if sales_net is None:
                    sales_net = Decimal("0.000")
                if sales_refund is None:
                    sales_refund = Decimal("0.000")
                if fba_fee is None:
                    fba_fee = Decimal("0.000")
                if amz_fee is None:
                    amz_fee = Decimal("0.000")
                if marketing_fee is None:
                    marketing_fee = Decimal("0.000")
                if ad_fee is None:
                    ad_fee = Decimal("0.000")
                if inventory is None:
                    inventory = Decimal("0.000")
                if inventory_clearance is None:
                    inventory_clearance = Decimal("0.000")
                if inventory_disposal is None:
                    inventory_disposal = Decimal("0.000")
                if inventory_remove is None:
                    inventory_remove = Decimal("0.000")
                if aged_inv_surcharge_total is None:
                    aged_inv_surcharge_total = Decimal("0.000")
                if aged_inv_charged_qty is None:
                    aged_inv_charged_qty = Decimal("0.000")
                if storage_util_surcharge_total is None:
                    storage_util_surcharge_total = Decimal("0.000")
                if storage_util_charged_qty is None:
                    storage_util_charged_qty = Decimal("0.000")
                if sponsored_prod_charged_qty is None:
                    sponsored_prod_charged_qty = Decimal("0.000")
                if asin_product is None:
                    asin_product = Decimal("0.000")
                if asin_intl_fee is None:
                    asin_intl_fee = Decimal("0.000")
                if refund_rate is None and sales_num is not None and sales_num != Decimal("0"):
                    refund_rate = (sales_refund / sales_num).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

                if not asin and not sku:
                    parse_status = "FAILED"
                    parse_error = "missing asin and sku"
                    failed_rows += 1
                else:
                    success_rows += 1

                std_row = StgAmzStdRow(
                    batch_id=batch.id,
                    raw_row_id=raw_row.id,
                    store_id=batch.store_id,
                    asin=asin,
                    sku=sku,
                    date_m=date_m,
                    models=_find_field_value(raw_map, header_map, "models"),
                    title=_find_field_value(raw_map, header_map, "title"),
                    gmv=gmv,
                    payment=payment,
                    payment_rate=payment_rate,
                    cost_platforms=cost_platforms,
                    sales_num=sales_num,
                    sales_net=sales_net,
                    sales_refund=sales_refund,
                    fba_fee=fba_fee,
                    amz_fee=amz_fee,
                    marketing_fee=marketing_fee,
                    ad_fee=ad_fee,
                    coupon_fee=coupon_fee,
                    refund_man_fee=refund_man_fee,
                    refund_op_fee=refund_op_fee,
                    warehouse_fee_monthly=warehouse_fee_monthly,
                    disposal_fee=disposal_fee,
                    remove_fee=remove_fee,
                    inventory=inventory,
                    inventory_clearance=inventory_clearance,
                    inventory_disposal=inventory_disposal,
                    inventory_remove=inventory_remove,
                    aged_inv_surcharge_total=aged_inv_surcharge_total,
                    aged_inv_charged_qty=aged_inv_charged_qty,
                    storage_util_surcharge_total=storage_util_surcharge_total,
                    storage_util_charged_qty=storage_util_charged_qty,
                    sponsored_prod_charged_qty=sponsored_prod_charged_qty,
                    asin_product=asin_product,
                    asin_intl_fee=asin_intl_fee,
                    refund_rate=refund_rate,
                    match_status="UNMATCHED",
                    parse_status=parse_status,
                    parse_error=parse_error,
                )
                db.add(std_row)
            except Exception as exc:
                failed_rows += 1
                db.add(
                    StgAmzStdRow(
                        batch_id=batch.id,
                        raw_row_id=raw_row.id,
                        store_id=batch.store_id,
                        date_m=batch.period_month,
                        match_status="UNMATCHED",
                        parse_status="FAILED",
                        parse_error=str(exc)[:500],
                    )
                )

        db.execute(
            update(ImportBatch)
            .where(ImportBatch.id == batch.id)
            .values(
                status="STANDARDIZED",
                success_rows=success_rows,
                failed_rows=failed_rows,
                error_message=None,
            )
        )
        db.commit()
        latest_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch.id))
        if latest_batch is None:
            raise ImportValidationError("batch not found")
        return latest_batch
    except Exception as exc:
        db.rollback()
        latest_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
        if latest_batch is None:
            raise
        db.execute(
            update(ImportBatch)
            .where(ImportBatch.id == batch_id)
            .values(status="FAILED", error_message=str(exc)[:1000])
        )
        db.commit()
        latest_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
        if latest_batch is None:
            raise
        return latest_batch


def list_stg_rows_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    parse_status: str | None,
    match_status: str | None,
    asin: str | None,
    sku: str | None,
    sort_by: str | None,
    sort_order: str | None,
) -> tuple[list[StgAmzStdRow], int]:
    _ = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    stmt = select(StgAmzStdRow).where(StgAmzStdRow.batch_id == batch_id)
    count_stmt = select(func.count(StgAmzStdRow.id)).where(StgAmzStdRow.batch_id == batch_id)

    if parse_status:
        normalized = parse_status.upper()
        if normalized not in {"SUCCESS", "FAILED"}:
            raise ImportValidationError("invalid parse_status")
        stmt = stmt.where(StgAmzStdRow.parse_status == normalized)
        count_stmt = count_stmt.where(StgAmzStdRow.parse_status == normalized)
    if match_status:
        normalized_match = match_status.upper()
        if normalized_match not in {"UNMATCHED", "AUTO_MATCHED", "MANUAL_MATCHED", "MANUAL_CONFIRMED", "MATCH_FAILED"}:
            raise ImportValidationError("invalid match_status")
        stmt = stmt.where(StgAmzStdRow.match_status == normalized_match)
        count_stmt = count_stmt.where(StgAmzStdRow.match_status == normalized_match)
    if asin:
        like_value = f"%{asin.strip()}%"
        stmt = stmt.where(StgAmzStdRow.asin.like(like_value))
        count_stmt = count_stmt.where(StgAmzStdRow.asin.like(like_value))
    if sku:
        like_value = f"%{sku.strip()}%"
        stmt = stmt.where(StgAmzStdRow.sku.like(like_value))
        count_stmt = count_stmt.where(StgAmzStdRow.sku.like(like_value))

    sortable_fields = {
        "id", "batch_id", "raw_row_id", "store_id", "listing_id", "spec_id", "asin", "sku", "date_m",
        "models", "title", "gmv", "payment", "payment_rate", "cost_platforms",
        "sales_num", "sales_net", "sales_refund", "fba_fee", "amz_fee",
        "marketing_fee", "ad_fee", "coupon_fee", "refund_man_fee", "refund_op_fee",
        "warehouse_fee_monthly", "disposal_fee", "remove_fee", "inventory",
        "inventory_clearance", "inventory_disposal", "inventory_remove", "aged_inv_surcharge_total",
        "aged_inv_charged_qty", "storage_util_surcharge_total", "storage_util_charged_qty",
        "sponsored_prod_charged_qty",
        "asin_product", "asin_intl_fee", "refund_rate", "match_status", "parse_status",
    }
    final_sort_by = sort_by if sort_by in sortable_fields else "id"
    final_sort_order = (sort_order or "asc").lower()
    sort_col = getattr(StgAmzStdRow, final_sort_by)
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


def match_spec_and_fill_cost(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> dict[str, int | str]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    if batch.status == "MATCHING":
        # Recover retriable batches that may be left in MATCHING unexpectedly
        # (e.g. process restart / previous interrupted request).
        batch.status = "STANDARDIZED"
        db.commit()
        db.refresh(batch)
    entry_status = batch.status
    success_row_count = int(
        db.scalar(
            select(func.count(StgAmzStdRow.id))
            .where(StgAmzStdRow.batch_id == batch.id)
            .where(StgAmzStdRow.parse_status == "SUCCESS")
        ) or 0
    )
    if success_row_count == 0:
        raise ImportValidationError("batch must be STANDARDIZED before matching")

    lock_condition = and_(
        ImportBatch.id == batch.id,
        ImportBatch.status.in_(["STANDARDIZED", "RAW_SAVED"]),
    )
    lock_result = db.execute(
        update(ImportBatch)
        .where(lock_condition)
        .values(status="MATCHING", error_message=None)
    )
    if lock_result.rowcount == 0:
        raise ImportValidationError("batch is matching")
    db.commit()

    try:
        rows = list(
            db.scalars(
                select(StgAmzStdRow)
                .where(StgAmzStdRow.batch_id == batch.id)
                .where(StgAmzStdRow.parse_status == "SUCCESS")
                .order_by(StgAmzStdRow.id.asc())
            ).all()
        )

        if not rows:
            batch.unmatched_spec_rows = 0
            batch.error_message = None
            db.commit()
            return {
                "batch_id": batch.id,
                "status": batch.status,
                "total_rows": 0,
                "matched_rows": 0,
                "unmatched_rows": 0,
            }

        store = db.scalar(select(Store).where(Store.id == batch.store_id))
        if store is None:
            raise ImportValidationError("store not found")
        marketplace = (store.marketplace or "").strip().lower()
        currency_code = (store.currency_code or "").strip().upper()
        if not currency_code:
            raise ImportValidationError("store currency_code is required")
        try:
            fx_rate_to_usd = resolve_fx_rate_to_usd(
                db,
                period_month=batch.period_month,
                source_currency=currency_code,
            )
        except ExchangeRateValidationError as exc:
            raise ImportValidationError(str(exc))

        rules = list(
            db.scalars(
                select(SpecRule)
                .join(Spec, SpecRule.spec_id == Spec.id)
                .where(SpecRule.is_active == 1)
                .where(Spec.is_active == 1)
                .where(
                    or_(
                        func.lower(Spec.marketplace) == "all",
                        func.lower(Spec.marketplace) == marketplace,
                    )
                )
                .order_by(SpecRule.priority.asc(), Spec.priority.asc(), SpecRule.id.asc())
            ).all()
        )
        spec_by_id = {
            item.id: item
            for item in db.scalars(
                select(Spec)
                .where(Spec.is_active == 1)
                .where(
                    or_(
                        func.lower(Spec.marketplace) == "all",
                        func.lower(Spec.marketplace) == marketplace,
                    )
                )
            ).all()
        }

        store_id = rows[0].store_id
        sku_set = {item.sku for item in rows if item.sku}
        asin_set = {item.asin for item in rows if item.asin}
        listing_stmt = (
            select(ProductListing)
            .where(ProductListing.store_id == store_id)
            .where(ProductListing.status == "ENABLED")
        )
        if sku_set or asin_set:
            conditions = []
            if sku_set:
                conditions.append(ProductListing.sku.in_(sku_set))
            if asin_set:
                conditions.append(ProductListing.asin.in_(asin_set))
            listing_stmt = listing_stmt.where(or_(*conditions))
        listings = list(db.scalars(listing_stmt).all())

        listing_by_sku: dict[str, ProductListing] = {}
        listing_by_asin: dict[str, ProductListing] = {}
        for item in listings:
            if item.sku and item.sku not in listing_by_sku:
                listing_by_sku[item.sku] = item
            if item.asin and item.asin not in listing_by_asin:
                listing_by_asin[item.asin] = item

        matched_rows = 0
        unmatched_rows = 0
        abnormal_rows = 0
        for row in rows:
            listing = None
            if row.sku and row.sku in listing_by_sku:
                listing = listing_by_sku[row.sku]
            elif row.asin and row.asin in listing_by_asin:
                listing = listing_by_asin[row.asin]

            matched_spec_id = _match_spec_id_for_row(rules, row)
            if matched_spec_id is None and listing and listing.spec_id is not None:
                matched_spec_id = listing.spec_id

            resolved_spec = spec_by_id.get(matched_spec_id) if matched_spec_id else None

            product_cost_filled = False
            intl_cost_filled = False
            if listing and listing.unit_product_cost is not None:
                row.asin_product = listing.unit_product_cost
                product_cost_filled = True
            elif resolved_spec and resolved_spec.unit_product_cost is not None:
                row.asin_product = resolved_spec.unit_product_cost
                product_cost_filled = True

            if listing and listing.unit_intl_fee is not None:
                row.asin_intl_fee = listing.unit_intl_fee
                intl_cost_filled = True
            elif resolved_spec and resolved_spec.unit_intl_fee is not None:
                row.asin_intl_fee = resolved_spec.unit_intl_fee
                intl_cost_filled = True

            row.listing_id = listing.id if listing else None
            row.spec_id = matched_spec_id
            row.currency_code = currency_code
            row.fx_rate_to_usd = fx_rate_to_usd
            if row.gmv is not None:
                row.gmv_usd = (Decimal(str(row.gmv)) * fx_rate_to_usd).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
            else:
                row.gmv_usd = None
            if row.payment is not None:
                row.payment_usd = (Decimal(str(row.payment)) * fx_rate_to_usd).quantize(
                    Decimal("0.001"),
                    rounding=ROUND_HALF_UP,
                )
            else:
                row.payment_usd = None
            if row.marketing_fee is not None:
                row.marketing_fee_usd = (Decimal(str(row.marketing_fee)) * fx_rate_to_usd).quantize(
                    Decimal("0.001"),
                    rounding=ROUND_HALF_UP,
                )
            else:
                row.marketing_fee_usd = None

            if row.gmv_usd is not None and row.payment_usd is not None:
                row.cost_platforms_usd = (Decimal(str(row.gmv_usd)) - Decimal(str(row.payment_usd))).quantize(
                    Decimal("0.001"),
                    rounding=ROUND_HALF_UP,
                )
            else:
                row.cost_platforms_usd = None

            cost_qty = (
                Decimal(str(row.sales_num or 0))
                + Decimal(str(row.inventory_clearance or 0))
                + Decimal(str(row.inventory_disposal or 0))
                + Decimal(str(row.inventory_remove or 0))
            )
            unit_cost = Decimal(str(row.asin_product or 0)) + Decimal(str(row.asin_intl_fee or 0))
            if row.cost_platforms_usd is not None:
                row.total_cost_usd = (Decimal(str(row.cost_platforms_usd)) + cost_qty * unit_cost).quantize(
                    Decimal("0.001"),
                    rounding=ROUND_HALF_UP,
                )
            else:
                row.total_cost_usd = None
            if row.payment_usd is not None:
                row.gross_profit_usd = (Decimal(str(row.payment_usd)) - cost_qty * unit_cost).quantize(
                    Decimal("0.001"),
                    rounding=ROUND_HALF_UP,
                )
            else:
                row.gross_profit_usd = None
            if row.gmv_usd is not None and row.total_cost_usd is not None:
                row.estimated_gross_profit_usd = (Decimal(str(row.gmv_usd)) - Decimal(str(row.total_cost_usd))).quantize(
                    Decimal("0.001"),
                    rounding=ROUND_HALF_UP,
                )
            else:
                row.estimated_gross_profit_usd = None

            if not product_cost_filled or not intl_cost_filled:
                abnormal_rows += 1
                marker = "cost fallback failed: asin_product or asin_intl_fee is null"
                if row.parse_error:
                    if marker not in row.parse_error:
                        row.parse_error = f"{row.parse_error}; {marker}"[:500]
                else:
                    row.parse_error = marker
            if matched_spec_id is not None:
                row.match_status = "AUTO_MATCHED"
                matched_rows += 1
            else:
                row.match_status = "MATCH_FAILED"
                unmatched_rows += 1

        batch.unmatched_spec_rows = unmatched_rows
        batch.abnormal_amount_rows = abnormal_rows
        batch.error_message = None
        db.commit()
        db.refresh(batch)

        return {
            "batch_id": batch.id,
            "status": batch.status,
            "total_rows": len(rows),
            "matched_rows": matched_rows,
            "unmatched_rows": unmatched_rows,
        }
    except ImportValidationError as exc:
        db.rollback()
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
        if batch is None:
            raise
        if success_row_count > 0:
            batch.status = "STANDARDIZED"
        else:
            batch.status = entry_status
        batch.error_message = str(exc)[:1000]
        db.commit()
        db.refresh(batch)
        raise
    except Exception as exc:
        db.rollback()
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
        if batch is None:
            raise
        batch.status = "FAILED"
        batch.error_message = str(exc)[:1000]
        db.commit()
        db.refresh(batch)
        raise ImportExecutionError(batch.error_message or "match failed")


def bulk_assign_spec_for_stg_rows(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    row_ids: list[int],
    spec_id: int,
) -> dict[str, int]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    normalized_row_ids = sorted({int(item) for item in row_ids if int(item) > 0})
    if not normalized_row_ids:
        raise ImportValidationError("row_ids is required")

    spec = db.scalar(select(Spec).where(Spec.id == spec_id).where(Spec.is_active == 1))
    if spec is None:
        raise ImportValidationError("spec not found")

    store = db.scalar(select(Store).where(Store.id == batch.store_id))
    if store is None:
        raise ImportValidationError("store not found")
    store_marketplace = (store.marketplace or "").strip().lower()
    spec_marketplace = (spec.marketplace or "").strip().lower()
    if spec_marketplace not in {"all", store_marketplace}:
        raise ImportValidationError("spec marketplace does not match store marketplace")

    rows = list(
        db.scalars(
            select(StgAmzStdRow)
            .where(StgAmzStdRow.batch_id == batch.id)
            .where(StgAmzStdRow.id.in_(normalized_row_ids))
            .where(StgAmzStdRow.parse_status == "SUCCESS")
        ).all()
    )
    found_ids = {item.id for item in rows}
    missing_ids = [item for item in normalized_row_ids if item not in found_ids]
    if missing_ids:
        raise ImportValidationError("some row_ids are invalid for current batch")

    for row in rows:
        row.spec_id = spec.id
        if spec.unit_product_cost is not None:
            row.asin_product = spec.unit_product_cost
        if spec.unit_intl_fee is not None:
            row.asin_intl_fee = spec.unit_intl_fee
        row.match_status = "MANUAL_MATCHED"

    db.commit()
    return {"batch_id": batch.id, "updated_rows": len(rows)}


def auto_create_listings_from_stg(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> dict[str, int]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    rows = list(
        db.scalars(
            select(StgAmzStdRow)
            .where(StgAmzStdRow.batch_id == batch.id)
            .where(StgAmzStdRow.parse_status == "SUCCESS")
            .order_by(StgAmzStdRow.id.asc())
        ).all()
    )
    scanned_rows = len(rows)

    candidate_rows = 0
    hit_existing_rows = 0
    created_rows = 0
    updated_rows = 0
    skipped_rows = 0
    error_rows = 0

    if not rows:
        result = db.scalar(
            select(ImportBatchAutoListingResult).where(ImportBatchAutoListingResult.batch_id == batch.id)
        )
        if result is None:
            result = ImportBatchAutoListingResult(
                batch_id=batch.id,
                executed_by=user_id,
            )
            db.add(result)
        result.scanned_rows = 0
        result.candidate_rows = 0
        result.hit_existing_rows = 0
        result.created_rows = 0
        result.updated_rows = 0
        result.skipped_rows = 0
        result.error_rows = 0
        result.executed_by = user_id
        db.commit()
        db.refresh(result)
        return {
            "batch_id": batch.id,
            "scanned_rows": result.scanned_rows,
            "candidate_rows": result.candidate_rows,
            "hit_existing_rows": result.hit_existing_rows,
            "created_rows": result.created_rows,
            "updated_rows": result.updated_rows,
            "skipped_rows": result.skipped_rows,
            "error_rows": result.error_rows,
        }

    store_id = batch.store_id
    sku_set = {_normalize_optional_text(item.sku) for item in rows}
    asin_set = {_normalize_optional_text(item.asin) for item in rows}
    sku_set.discard(None)
    asin_set.discard(None)

    listing_stmt = select(ProductListing).where(ProductListing.store_id == store_id)
    if sku_set or asin_set:
        conditions = []
        if sku_set:
            conditions.append(ProductListing.sku.in_(sku_set))
        if asin_set:
            conditions.append(ProductListing.asin.in_(asin_set))
        listing_stmt = listing_stmt.where(or_(*conditions))
    listings = list(db.scalars(listing_stmt).all())

    listing_by_sku: dict[str, ProductListing] = {}
    listing_by_asin: dict[str, ProductListing] = {}
    for item in listings:
        sku_key = _normalize_optional_text(item.sku)
        asin_key = _normalize_optional_text(item.asin)
        if sku_key and sku_key not in listing_by_sku:
            listing_by_sku[sku_key] = item
        if asin_key and asin_key not in listing_by_asin:
            listing_by_asin[asin_key] = item

    updated_listing_ids: set[int] = set()
    for row in rows:
        row_store_id = row.store_id if row.store_id is not None else store_id
        asin = _normalize_optional_text(row.asin)
        sku = _normalize_optional_text(row.sku)
        title = _normalize_optional_text(row.title)
        models = _normalize_optional_text(row.models)

        if row_store_id != store_id:
            skipped_rows += 1
            continue
        if not asin and not sku:
            skipped_rows += 1
            continue

        candidate_rows += 1
        listing = None
        if sku:
            listing = listing_by_sku.get(sku)
        if listing is None and asin:
            listing = listing_by_asin.get(asin)

        if listing is not None:
            hit_existing_rows += 1
            changed = False
            if not _normalize_optional_text(listing.asin) and asin:
                listing.asin = asin
                changed = True
            if not _normalize_optional_text(listing.sku) and sku:
                listing.sku = sku
                changed = True
            if not _normalize_optional_text(listing.title) and title:
                listing.title = title
                changed = True
            if not _normalize_optional_text(listing.models_raw) and models:
                listing.models_raw = models
                changed = True
            if listing.spec_id is None and row.spec_id is not None:
                listing.spec_id = row.spec_id
                changed = True
            if listing.unit_product_cost is None and row.asin_product is not None:
                listing.unit_product_cost = row.asin_product
                changed = True
            if listing.unit_intl_fee is None and row.asin_intl_fee is not None:
                listing.unit_intl_fee = row.asin_intl_fee
                changed = True
            if changed and listing.id not in updated_listing_ids:
                updated_rows += 1
                updated_listing_ids.add(listing.id)
            continue

        # product_listing has NOT NULL constraints on asin/sku/title; keep behavior non-destructive and explicit.
        if not asin or not sku:
            skipped_rows += 1
            continue
        create_title = title or asin or sku
        if not create_title:
            skipped_rows += 1
            continue

        new_listing = ProductListing(
            store_id=store_id,
            asin=asin,
            sku=sku,
            title=create_title,
            models_raw=models,
            spec_id=row.spec_id,
            unit_product_cost=row.asin_product,
            unit_intl_fee=row.asin_intl_fee,
            match_status="UNMATCHED",
            status="ENABLED",
        )
        db.add(new_listing)
        try:
            with db.begin_nested():
                db.flush()
        except IntegrityError:
            if db.contains(new_listing):
                db.expunge(new_listing)
            existing = db.scalar(
                select(ProductListing)
                .where(ProductListing.store_id == store_id)
                .where(ProductListing.sku == sku)
            ) or (
                db.scalar(
                    select(ProductListing)
                    .where(ProductListing.store_id == store_id)
                    .where(ProductListing.asin == asin)
                )
            )
            if existing is None:
                error_rows += 1
                continue
            listing_by_sku[sku] = existing
            listing_by_asin[asin] = existing
            hit_existing_rows += 1
            continue
        except SQLAlchemyError:
            if db.contains(new_listing):
                db.expunge(new_listing)
            error_rows += 1
            continue

        created_rows += 1
        if sku:
            listing_by_sku[sku] = new_listing
        if asin:
            listing_by_asin[asin] = new_listing

    result = db.scalar(
        select(ImportBatchAutoListingResult).where(ImportBatchAutoListingResult.batch_id == batch.id)
    )
    if result is None:
        result = ImportBatchAutoListingResult(
            batch_id=batch.id,
            executed_by=user_id,
        )
        db.add(result)
    result.scanned_rows = scanned_rows
    result.candidate_rows = candidate_rows
    result.hit_existing_rows = hit_existing_rows
    result.created_rows = created_rows
    result.updated_rows = updated_rows
    result.skipped_rows = skipped_rows
    result.error_rows = error_rows
    result.executed_by = user_id
    db.commit()
    db.refresh(result)

    return {
        "batch_id": batch.id,
        "scanned_rows": result.scanned_rows,
        "candidate_rows": result.candidate_rows,
        "hit_existing_rows": result.hit_existing_rows,
        "created_rows": result.created_rows,
        "updated_rows": result.updated_rows,
        "skipped_rows": result.skipped_rows,
        "error_rows": result.error_rows,
    }


def get_auto_create_listings_result_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> dict[str, int]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    result = db.scalar(
        select(ImportBatchAutoListingResult).where(ImportBatchAutoListingResult.batch_id == batch.id)
    )
    if result is None:
        return {
            "batch_id": batch.id,
            "scanned_rows": 0,
            "candidate_rows": 0,
            "hit_existing_rows": 0,
            "created_rows": 0,
            "updated_rows": 0,
            "skipped_rows": 0,
            "error_rows": 0,
        }
    return {
        "batch_id": batch.id,
        "scanned_rows": result.scanned_rows,
        "candidate_rows": result.candidate_rows,
        "hit_existing_rows": result.hit_existing_rows,
        "created_rows": result.created_rows,
        "updated_rows": result.updated_rows,
        "skipped_rows": result.skipped_rows,
        "error_rows": result.error_rows,
    }


def list_unmatched_stg_rows_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
) -> tuple[list[StgAmzStdRow], int]:
    _ = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    stmt = (
        select(StgAmzStdRow)
        .where(StgAmzStdRow.batch_id == batch_id)
        .where(StgAmzStdRow.parse_status == "SUCCESS")
        .where(or_(StgAmzStdRow.spec_id.is_(None), StgAmzStdRow.match_status.in_(["UNMATCHED", "MATCH_FAILED"])))
    )
    count_stmt = (
        select(func.count(StgAmzStdRow.id))
        .where(StgAmzStdRow.batch_id == batch_id)
        .where(StgAmzStdRow.parse_status == "SUCCESS")
        .where(or_(StgAmzStdRow.spec_id.is_(None), StgAmzStdRow.match_status.in_(["UNMATCHED", "MATCH_FAILED"])))
    )

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(StgAmzStdRow.id.asc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def calculate_fact_product_month(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> dict[str, int | str]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    rows = list(
        db.scalars(
            select(StgAmzStdRow)
            .where(StgAmzStdRow.batch_id == batch.id)
            .where(StgAmzStdRow.parse_status == "SUCCESS")
            .order_by(StgAmzStdRow.id.asc())
        ).all()
    )
    if not rows:
        raise ImportValidationError("no stg success rows found for batch")

    lock_result = db.execute(
        update(ImportBatch)
        .where(ImportBatch.id == batch.id)
        .where(ImportBatch.status.in_(["MATCHING", "SUCCESS"]))
        .values(status="CALCULATING", error_message=None)
    )
    if lock_result.rowcount == 0:
        raise ImportValidationError("batch is not ready for calculating")
    db.commit()

    try:
        db.execute(delete(FactProductMonth).where(FactProductMonth.batch_id == batch.id))

        grouped: dict[tuple[int, date, str, str], dict[str, Any]] = {}
        for item in rows:
            asin = _normalize_optional_text(item.asin)
            sku = _normalize_optional_text(item.sku)
            if not asin or not sku:
                continue
            period_month = batch.period_month
            key = (item.store_id, period_month, asin, sku)
            if key not in grouped:
                grouped[key] = {
                    "batch_id": batch.id,
                    "store_id": item.store_id,
                    "period_month": period_month,
                    "asin": asin,
                    "sku": sku,
                    "listing_id": item.listing_id,
                    "spec_id": item.spec_id,
                    "title": _normalize_optional_text(item.title),
                    "gmv": Decimal("0"),
                    "payment": Decimal("0"),
                    "cost_platforms": Decimal("0"),
                    "sales_num": Decimal("0"),
                    "sales_net": Decimal("0"),
                    "sales_refund": Decimal("0"),
                    "fba_fee": Decimal("0"),
                    "amz_fee": Decimal("0"),
                    "marketing_fee": Decimal("0"),
                    "ad_fee": Decimal("0"),
                    "inventory": Decimal("0"),
                    "inventory_clearance": Decimal("0"),
                    "inventory_disposal": Decimal("0"),
                    "inventory_remove": Decimal("0"),
                    "aged_inv_surcharge_total": Decimal("0"),
                    "aged_inv_charged_qty": Decimal("0"),
                    "storage_util_surcharge_total": Decimal("0"),
                    "storage_util_charged_qty": Decimal("0"),
                    "sponsored_prod_charged_qty": Decimal("0"),
                    "unit_product_cost": _to_decimal(item.asin_product),
                    "unit_intl_fee": _to_decimal(item.asin_intl_fee),
                }
            g = grouped[key]
            g["gmv"] += _to_decimal(item.gmv)
            g["payment"] += _to_decimal(item.payment)
            g["sales_num"] += _to_decimal(item.sales_num)
            g["sales_net"] += _to_decimal(item.sales_net)
            g["sales_refund"] += _to_decimal(item.sales_refund)
            g["fba_fee"] += _to_decimal(item.fba_fee)
            g["amz_fee"] += _to_decimal(item.amz_fee)
            g["marketing_fee"] += _to_decimal(item.marketing_fee)
            g["ad_fee"] += _to_decimal(item.ad_fee)
            g["inventory"] += _to_decimal(item.inventory)
            g["inventory_clearance"] += _to_decimal(item.inventory_clearance)
            g["inventory_disposal"] += _to_decimal(item.inventory_disposal)
            g["inventory_remove"] += _to_decimal(item.inventory_remove)
            g["aged_inv_surcharge_total"] += _to_decimal(item.aged_inv_surcharge_total)
            g["aged_inv_charged_qty"] += _to_decimal(item.aged_inv_charged_qty)
            g["storage_util_surcharge_total"] += _to_decimal(item.storage_util_surcharge_total)
            g["storage_util_charged_qty"] += _to_decimal(item.storage_util_charged_qty)
            g["sponsored_prod_charged_qty"] += _to_decimal(item.sponsored_prod_charged_qty)
            if g["listing_id"] is None and item.listing_id is not None:
                g["listing_id"] = item.listing_id
            if g["spec_id"] is None and item.spec_id is not None:
                g["spec_id"] = item.spec_id
            if not g["title"] and _normalize_optional_text(item.title):
                g["title"] = _normalize_optional_text(item.title)

        created_rows = 0
        for g in grouped.values():
            cost_qty = g["sales_num"] + g["inventory_clearance"] + g["inventory_disposal"] + g["inventory_remove"]
            total_product_cost = cost_qty * g["unit_product_cost"]
            total_intl_fee = cost_qty * g["unit_intl_fee"]
            # PRD fixed formula: CostPlatforms = GMV - Payment
            g["cost_platforms"] = g["gmv"] - g["payment"]
            total_cost = g["cost_platforms"] + total_product_cost + total_intl_fee
            gross_profit = g["payment"] - total_product_cost - total_intl_fee
            estimated_gross_profit = g["gmv"] - total_cost
            payment_rate = _safe_div(g["payment"], g["gmv"], "0.000001")
            profit_rate = _safe_div(estimated_gross_profit, g["gmv"], "0.000001")
            refund_rate = _safe_div(g["sales_refund"], g["sales_num"], "0.000001")
            marketing_rate = _safe_div(g["marketing_fee"], g["gmv"], "0.000001")
            avg_order_price = _safe_div(g["gmv"], g["sales_num"], "0.001")
            inventory_gmv_ratio = _safe_div(g["gmv"], g["inventory"], "0.000001")
            turnover_months = _safe_div(g["inventory"], g["sales_num"], "0.000001")
            disposal_inventory_rate = _safe_div(g["inventory_disposal"], g["inventory"], "0.000001")
            cost_gmv_rate = _safe_div(total_cost, g["gmv"], "0.000001")
            ad_gmv_rate = _safe_div(g["ad_fee"], g["gmv"], "0.000001")

            db.add(
                FactProductMonth(
                    batch_id=g["batch_id"],
                    store_id=g["store_id"],
                    period_month=g["period_month"],
                    asin=g["asin"],
                    sku=g["sku"],
                    listing_id=g["listing_id"],
                    spec_id=g["spec_id"],
                    title=g["title"],
                    gmv=_q3(g["gmv"]),
                    payment=_q3(g["payment"]),
                    cost_platforms=_q3(g["cost_platforms"]),
                    sales_num=_q3(g["sales_num"]),
                    sales_net=_q3(g["sales_net"]),
                    sales_refund=_q3(g["sales_refund"]),
                    fba_fee=_q3(g["fba_fee"]),
                    amz_fee=_q3(g["amz_fee"]),
                    marketing_fee=_q3(g["marketing_fee"]),
                    ad_fee=_q3(g["ad_fee"]),
                    inventory=_q3(g["inventory"]),
                    inventory_clearance=_q3(g["inventory_clearance"]),
                    inventory_disposal=_q3(g["inventory_disposal"]),
                    inventory_remove=_q3(g["inventory_remove"]),
                    aged_inv_surcharge_total=_q3(g["aged_inv_surcharge_total"]),
                    aged_inv_charged_qty=_q3(g["aged_inv_charged_qty"]),
                    storage_util_surcharge_total=_q3(g["storage_util_surcharge_total"]),
                    storage_util_charged_qty=_q3(g["storage_util_charged_qty"]),
                    sponsored_prod_charged_qty=_q3(g["sponsored_prod_charged_qty"]),
                    unit_product_cost=_q3(g["unit_product_cost"]),
                    unit_intl_fee=_q3(g["unit_intl_fee"]),
                    cost_qty=_q3(cost_qty),
                    total_product_cost=_q3(total_product_cost),
                    total_intl_fee=_q3(total_intl_fee),
                    total_cost=_q3(total_cost),
                    gross_profit=_q3(gross_profit),
                    estimated_gross_profit=_q3(estimated_gross_profit),
                    payment_rate=_fit_ratio_9_6(payment_rate),
                    profit_rate=_fit_ratio_9_6(profit_rate),
                    refund_rate=_fit_ratio_9_6(refund_rate),
                    marketing_rate=_fit_ratio_9_6(marketing_rate),
                    avg_order_price=_q3(avg_order_price) if avg_order_price is not None else None,
                    inventory_gmv_ratio=_fit_ratio_9_6(inventory_gmv_ratio),
                    turnover_months=_fit_ratio_9_6(turnover_months),
                    disposal_inventory_rate=_fit_ratio_9_6(disposal_inventory_rate),
                    cost_gmv_rate=_fit_ratio_9_6(cost_gmv_rate),
                    ad_gmv_rate=_fit_ratio_9_6(ad_gmv_rate),
                    is_active=1,
                    is_deleted=0,
                )
            )
            created_rows += 1

        batch.status = "SUCCESS"
        batch.error_message = None
        db.commit()
        db.refresh(batch)
        return {
            "batch_id": batch.id,
            "status": batch.status,
            "fact_rows": created_rows,
        }
    except Exception as exc:
        db.rollback()
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == batch_id))
        if batch is None:
            raise
        batch.status = "FAILED"
        batch.error_message = str(exc)[:1000]
        db.commit()
        db.refresh(batch)
        raise ImportExecutionError(batch.error_message or "fact calculate failed")


def list_fact_product_month_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    filters: dict[str, Any],
) -> tuple[list[FactProductMonth], int]:
    _ = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    stmt = (
        select(FactProductMonth)
        .where(FactProductMonth.batch_id == batch_id)
        .where(FactProductMonth.is_deleted == 0)
    )
    count_stmt = (
        select(func.count(FactProductMonth.id))
        .where(FactProductMonth.batch_id == batch_id)
        .where(FactProductMonth.is_deleted == 0)
    )

    include_inactive = bool(filters.get("include_inactive"))
    if not include_inactive:
        stmt = stmt.where(FactProductMonth.is_active == 1)
        count_stmt = count_stmt.where(FactProductMonth.is_active == 1)

    if filters.get("asin"):
        value = f"%{str(filters['asin']).strip()}%"
        stmt = stmt.where(FactProductMonth.asin.like(value))
        count_stmt = count_stmt.where(FactProductMonth.asin.like(value))
    if filters.get("sku"):
        value = f"%{str(filters['sku']).strip()}%"
        stmt = stmt.where(FactProductMonth.sku.like(value))
        count_stmt = count_stmt.where(FactProductMonth.sku.like(value))

    sortable_fields = {
        "id", "batch_id", "store_id", "period_month", "asin", "sku", "listing_id", "spec_id", "title",
        "gmv", "payment", "cost_platforms", "sales_num", "sales_net", "sales_refund", "fba_fee", "amz_fee",
        "marketing_fee", "ad_fee", "inventory", "inventory_clearance", "inventory_disposal", "inventory_remove",
        "aged_inv_surcharge_total", "aged_inv_charged_qty", "storage_util_surcharge_total",
        "storage_util_charged_qty", "sponsored_prod_charged_qty",
        "unit_product_cost", "unit_intl_fee", "cost_qty", "total_product_cost", "total_intl_fee", "total_cost",
        "gross_profit", "estimated_gross_profit", "payment_rate", "profit_rate", "refund_rate", "marketing_rate",
        "avg_order_price", "inventory_gmv_ratio", "turnover_months", "disposal_inventory_rate", "cost_gmv_rate",
        "ad_gmv_rate",
    }
    final_sort_by = filters.get("sort_by") if filters.get("sort_by") in sortable_fields else "id"
    final_sort_order = str(filters.get("sort_order") or "asc").lower()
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


def calculate_fact_store_month(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    store_id: int | None = None,
    period_month: date | None = None,
) -> dict[str, int | str]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    if batch.status != "SUCCESS":
        raise ImportValidationError("batch must be SUCCESS before calculating store fact")

    stmt = (
        select(FactProductMonth)
        .where(FactProductMonth.batch_id == batch.id)
        .where(FactProductMonth.is_deleted == 0)
    )
    if store_id is not None:
        stmt = stmt.where(FactProductMonth.store_id == store_id)
    if period_month is not None:
        stmt = stmt.where(FactProductMonth.period_month == period_month)
    rows = list(db.scalars(stmt.order_by(FactProductMonth.id.asc())).all())
    if not rows:
        raise ImportValidationError("no fact product rows found for batch scope")

    grouped: dict[tuple[int, date], dict[str, Decimal | int | date]] = {}
    for item in rows:
        key = (item.store_id, item.period_month)
        if key not in grouped:
            grouped[key] = {
                "batch_id": batch.id,
                "store_id": item.store_id,
                "period_month": item.period_month,
                "gmv": Decimal("0"),
                "payment": Decimal("0"),
                "cost_platforms": Decimal("0"),
                "sales_num": Decimal("0"),
                "inventory": Decimal("0"),
                "inventory_disposal": Decimal("0"),
                "aged_inv_surcharge_total": Decimal("0"),
                "aged_inv_charged_qty": Decimal("0"),
                "storage_util_surcharge_total": Decimal("0"),
                "storage_util_charged_qty": Decimal("0"),
                "sponsored_prod_charged_qty": Decimal("0"),
                "total_product_cost": Decimal("0"),
                "total_intl_fee": Decimal("0"),
                "total_cost": Decimal("0"),
                "gross_profit": Decimal("0"),
                "estimated_gross_profit": Decimal("0"),
                "sales_refund": Decimal("0"),
                "marketing_fee": Decimal("0"),
            }
        g = grouped[key]
        g["gmv"] += _to_decimal(item.gmv)
        g["payment"] += _to_decimal(item.payment)
        g["cost_platforms"] += _to_decimal(item.cost_platforms)
        g["sales_num"] += _to_decimal(item.sales_num)
        g["inventory"] += _to_decimal(item.inventory)
        g["inventory_disposal"] += _to_decimal(item.inventory_disposal)
        g["aged_inv_surcharge_total"] += _to_decimal(item.aged_inv_surcharge_total)
        g["aged_inv_charged_qty"] += _to_decimal(item.aged_inv_charged_qty)
        g["storage_util_surcharge_total"] += _to_decimal(item.storage_util_surcharge_total)
        g["storage_util_charged_qty"] += _to_decimal(item.storage_util_charged_qty)
        g["sponsored_prod_charged_qty"] += _to_decimal(item.sponsored_prod_charged_qty)
        g["total_product_cost"] += _to_decimal(item.total_product_cost)
        g["total_intl_fee"] += _to_decimal(item.total_intl_fee)
        g["total_cost"] += _to_decimal(item.total_cost)
        g["gross_profit"] += _to_decimal(item.gross_profit)
        g["estimated_gross_profit"] += _to_decimal(item.estimated_gross_profit)
        g["sales_refund"] += _to_decimal(item.sales_refund)
        g["marketing_fee"] += _to_decimal(item.marketing_fee)

    # Prefer SUMMARY-row inventory values from raw source when available.
    summary_rows = list(
        db.scalars(
            select(RawSourceRow)
            .where(RawSourceRow.batch_id == batch.id)
            .where(RawSourceRow.row_type == "SUMMARY")
            .order_by(RawSourceRow.id.asc())
        ).all()
    )
    if summary_rows:
        header_map_by_row = _load_row_headers_for_rows(db, [item.id for item in summary_rows])
        summary_inventory = Decimal("0")
        summary_inventory_disposal = Decimal("0")
        matched_summary_inventory = False
        matched_summary_disposal = False
        for raw_row in summary_rows:
            try:
                raw_map = json.loads(raw_row.raw_json or "{}")
            except Exception:
                continue
            if not isinstance(raw_map, dict):
                continue
            header_map = header_map_by_row.get(raw_row.id, {})
            inventory_text = _find_field_value(raw_map, header_map, "inventory")
            disposal_text = _find_field_value(raw_map, header_map, "inventory_disposal")
            inventory_value = _parse_decimal_value(inventory_text)
            disposal_value = _parse_decimal_value(disposal_text)
            if inventory_value is not None:
                summary_inventory += inventory_value
                matched_summary_inventory = True
            if disposal_value is not None:
                summary_inventory_disposal += disposal_value
                matched_summary_disposal = True

        if matched_summary_inventory or matched_summary_disposal:
            for (key_store_id, key_period_month), g in grouped.items():
                if key_store_id != batch.store_id or key_period_month != batch.period_month:
                    continue
                if matched_summary_inventory:
                    g["inventory"] = summary_inventory
                if matched_summary_disposal:
                    g["inventory_disposal"] = summary_inventory_disposal

    scope_filters = [FactStoreMonth.batch_id == batch.id]
    if store_id is not None:
        scope_filters.append(FactStoreMonth.store_id == store_id)
    if period_month is not None:
        scope_filters.append(FactStoreMonth.period_month == period_month)
    db.execute(delete(FactStoreMonth).where(*scope_filters))

    created_rows = 0
    for g in grouped.values():
        gmv = g["gmv"]
        payment = g["payment"]
        sales_num = g["sales_num"]
        inventory = g["inventory"]
        inventory_disposal = g["inventory_disposal"]
        estimated_gross_profit = g["estimated_gross_profit"]
        sales_refund = g["sales_refund"]
        marketing_fee = g["marketing_fee"]

        payment_rate = _safe_div(payment, gmv, "0.000001")
        profit_rate = _safe_div(estimated_gross_profit, gmv, "0.000001")
        refund_rate = _safe_div(sales_refund, sales_num, "0.000001")
        marketing_rate = _safe_div(marketing_fee, gmv, "0.000001")
        avg_order_price = _safe_div(gmv, sales_num, "0.001")
        inventory_gmv_ratio = _safe_div(gmv, inventory, "0.000001")
        turnover_months = _safe_div(inventory, sales_num, "0.000001")
        disposal_inventory_rate = _safe_div(inventory_disposal, inventory, "0.000001")

        db.add(
            FactStoreMonth(
                batch_id=int(g["batch_id"]),
                store_id=int(g["store_id"]),
                period_month=g["period_month"],
                gmv=_q3(gmv),
                payment=_q3(payment),
                cost_platforms=_q3(g["cost_platforms"]),
                sales_num=_q3(sales_num),
                inventory=_q3(inventory),
                inventory_disposal=_q3(inventory_disposal),
                aged_inv_surcharge_total=_q3(g["aged_inv_surcharge_total"]),
                aged_inv_charged_qty=_q3(g["aged_inv_charged_qty"]),
                storage_util_surcharge_total=_q3(g["storage_util_surcharge_total"]),
                storage_util_charged_qty=_q3(g["storage_util_charged_qty"]),
                sponsored_prod_charged_qty=_q3(g["sponsored_prod_charged_qty"]),
                total_product_cost=_q3(g["total_product_cost"]),
                total_intl_fee=_q3(g["total_intl_fee"]),
                total_cost=_q3(g["total_cost"]),
                gross_profit=_q3(g["gross_profit"]),
                estimated_gross_profit=_q3(estimated_gross_profit),
                payment_rate=_fit_ratio_9_6(payment_rate),
                profit_rate=_fit_ratio_9_6(profit_rate),
                refund_rate=_fit_ratio_9_6(refund_rate),
                marketing_rate=_fit_ratio_9_6(marketing_rate),
                avg_order_price=_q3(avg_order_price) if avg_order_price is not None else None,
                inventory_gmv_ratio=_fit_ratio_9_6(inventory_gmv_ratio),
                turnover_months=_fit_ratio_9_6(turnover_months),
                disposal_inventory_rate=_fit_ratio_9_6(disposal_inventory_rate),
                is_active=1,
                is_deleted=0,
            )
        )
        created_rows += 1

    db.commit()
    if store_id is None and period_month is None and batch.status == "SUCCESS":
        switch_batch_cover_active(
            db,
            batch_id=batch.id,
            user_id=user_id,
            roles=roles,
        )
    return {
        "batch_id": batch.id,
        "status": batch.status,
        "fact_rows": created_rows,
    }


def list_fact_store_month_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    filters: dict[str, Any],
) -> tuple[list[FactStoreMonth], int]:
    _ = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    stmt = (
        select(FactStoreMonth)
        .where(FactStoreMonth.batch_id == batch_id)
        .where(FactStoreMonth.is_deleted == 0)
    )
    count_stmt = (
        select(func.count(FactStoreMonth.id))
        .where(FactStoreMonth.batch_id == batch_id)
        .where(FactStoreMonth.is_deleted == 0)
    )

    include_inactive = bool(filters.get("include_inactive"))
    if not include_inactive:
        stmt = stmt.where(FactStoreMonth.is_active == 1)
        count_stmt = count_stmt.where(FactStoreMonth.is_active == 1)

    if filters.get("store_id") is not None:
        stmt = stmt.where(FactStoreMonth.store_id == filters["store_id"])
        count_stmt = count_stmt.where(FactStoreMonth.store_id == filters["store_id"])
    if filters.get("period_month") is not None:
        stmt = stmt.where(FactStoreMonth.period_month == filters["period_month"])
        count_stmt = count_stmt.where(FactStoreMonth.period_month == filters["period_month"])

    sortable_fields = {
        "id", "batch_id", "store_id", "period_month", "gmv", "payment", "cost_platforms", "sales_num",
        "inventory", "inventory_disposal", "aged_inv_surcharge_total", "aged_inv_charged_qty",
        "storage_util_surcharge_total", "storage_util_charged_qty", "sponsored_prod_charged_qty",
        "total_product_cost", "total_intl_fee", "total_cost",
        "gross_profit", "estimated_gross_profit", "payment_rate", "profit_rate", "refund_rate",
        "marketing_rate", "avg_order_price", "inventory_gmv_ratio", "turnover_months", "disposal_inventory_rate",
    }
    final_sort_by = filters.get("sort_by") if filters.get("sort_by") in sortable_fields else "id"
    final_sort_order = str(filters.get("sort_order") or "asc").lower()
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


def switch_batch_cover_active(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> dict[str, int]:
    batch = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    if batch.status != "SUCCESS":
        raise ImportValidationError("batch must be SUCCESS before cover switch")

    has_product_fact = bool(
        db.scalar(
            select(func.count(FactProductMonth.id))
            .where(FactProductMonth.batch_id == batch.id)
            .where(FactProductMonth.is_deleted == 0)
        )
        or 0
    )
    has_store_fact = bool(
        db.scalar(
            select(func.count(FactStoreMonth.id))
            .where(FactStoreMonth.batch_id == batch.id)
            .where(FactStoreMonth.is_deleted == 0)
        )
        or 0
    )
    if not has_product_fact and not has_store_fact:
        raise ImportValidationError("target batch has no fact data")

    locked_scope = list(
        db.scalars(
            select(ImportBatch)
            .where(ImportBatch.store_id == batch.store_id)
            .where(ImportBatch.period_month == batch.period_month)
            .where(ImportBatch.report_type == batch.report_type)
            .where(ImportBatch.status.in_(["SUCCESS", "COVERED"]))
            .order_by(ImportBatch.id.desc())
            .with_for_update()
        ).all()
    )
    batch_map = {item.id: item for item in locked_scope}
    if batch.id not in batch_map:
        raise ImportValidationError("batch not in switch scope")

    siblings = [item for item in locked_scope if item.id != batch.id]
    sibling_ids = [item.id for item in siblings]
    success_sibling_ids = [item.id for item in siblings if item.status == "SUCCESS"]

    product_deactivated = 0
    product_activated = 0
    store_deactivated = 0
    store_activated = 0

    active_sibling_ids: set[int] = set()
    if sibling_ids:
        product_active_ids = db.scalars(
            select(FactProductMonth.batch_id)
            .where(FactProductMonth.batch_id.in_(sibling_ids))
            .where(FactProductMonth.is_active == 1)
            .where(FactProductMonth.is_deleted == 0)
        ).all()
        store_active_ids = db.scalars(
            select(FactStoreMonth.batch_id)
            .where(FactStoreMonth.batch_id.in_(sibling_ids))
            .where(FactStoreMonth.is_active == 1)
            .where(FactStoreMonth.is_deleted == 0)
        ).all()
        active_sibling_ids = set(product_active_ids) | set(store_active_ids)

        product_deactivated = db.execute(
            update(FactProductMonth)
            .where(FactProductMonth.batch_id.in_(sibling_ids))
            .where(FactProductMonth.is_active == 1)
            .where(FactProductMonth.is_deleted == 0)
            .values(is_active=0)
        ).rowcount or 0
        store_deactivated = db.execute(
            update(FactStoreMonth)
            .where(FactStoreMonth.batch_id.in_(sibling_ids))
            .where(FactStoreMonth.is_active == 1)
            .where(FactStoreMonth.is_deleted == 0)
            .values(is_active=0)
        ).rowcount or 0

    product_activated = db.execute(
        update(FactProductMonth)
        .where(FactProductMonth.batch_id == batch.id)
        .where(FactProductMonth.is_deleted == 0)
        .where(or_(FactProductMonth.is_active == 0, FactProductMonth.is_active.is_(None)))
        .values(is_active=1)
    ).rowcount or 0
    store_activated = db.execute(
        update(FactStoreMonth)
        .where(FactStoreMonth.batch_id == batch.id)
        .where(FactStoreMonth.is_deleted == 0)
        .where(or_(FactStoreMonth.is_active == 0, FactStoreMonth.is_active.is_(None)))
        .values(is_active=1)
    ).rowcount or 0

    covered_batches = 0
    if success_sibling_ids:
        covered_batches = db.execute(
            update(ImportBatch)
            .where(ImportBatch.id.in_(success_sibling_ids))
            .values(status="COVERED")
        ).rowcount or 0
    if active_sibling_ids:
        batch.previous_active_batch_id = sorted(active_sibling_ids, reverse=True)[0]
    elif success_sibling_ids:
        batch.previous_active_batch_id = success_sibling_ids[0]

    db.commit()
    db.refresh(batch)
    return {
        "batch_id": batch.id,
        "covered_batches": covered_batches,
        "product_deactivated": product_deactivated,
        "product_activated": product_activated,
        "store_deactivated": store_deactivated,
        "store_activated": store_activated,
    }


def list_import_sheets_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
) -> list[ImportSheet]:
    _ = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)
    return list(
        db.scalars(
            select(ImportSheet)
            .where(ImportSheet.batch_id == batch_id)
            .order_by(ImportSheet.sheet_no.asc(), ImportSheet.id.asc())
        ).all()
    )


def list_raw_rows_for_user(
    db: Session,
    *,
    batch_id: int,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    sheet_id: int | None,
    row_type: str | None,
) -> tuple[list[RawSourceRow], int]:
    _ = get_import_batch_for_user(db, batch_id=batch_id, user_id=user_id, roles=roles)

    stmt = select(RawSourceRow).where(RawSourceRow.batch_id == batch_id)
    count_stmt = select(func.count(RawSourceRow.id)).where(RawSourceRow.batch_id == batch_id)

    if sheet_id is not None:
        stmt = stmt.where(RawSourceRow.sheet_id == sheet_id)
        count_stmt = count_stmt.where(RawSourceRow.sheet_id == sheet_id)
    if row_type:
        normalized = row_type.upper()
        if normalized not in {"HEADER", "DETAIL", "SUMMARY", "UNKNOWN"}:
            raise ImportValidationError("invalid row_type")
        stmt = stmt.where(RawSourceRow.row_type == normalized)
        count_stmt = count_stmt.where(RawSourceRow.row_type == normalized)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(RawSourceRow.sheet_id.asc(), RawSourceRow.row_no.asc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def list_raw_cells_for_user(
    db: Session,
    *,
    row_id: int,
    user_id: int,
    roles: list[str],
) -> list[RawSourceCell]:
    row = db.scalar(select(RawSourceRow).where(RawSourceRow.id == row_id))
    if row is None:
        raise ImportNotFoundError("raw row not found")
    _ = get_import_batch_for_user(db, batch_id=row.batch_id, user_id=user_id, roles=roles)

    return list(
        db.scalars(
            select(RawSourceCell)
            .where(RawSourceCell.row_id == row_id)
            .order_by(RawSourceCell.col_index.asc())
        ).all()
    )
