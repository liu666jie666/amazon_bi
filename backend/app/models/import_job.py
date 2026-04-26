from datetime import date
from datetime import datetime

from sqlalchemy import BigInteger
from sqlalchemy import Date
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import LargeBinary
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base

ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class ImportFile(Base):
    __tablename__ = "import_file"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_ext: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    storage_type: Mapped[str] = mapped_column(String(32), nullable=False, default="DB")
    storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_binary: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    uploaded_by: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("sys_user.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class ImportBatch(Base):
    __tablename__ = "import_batch"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    file_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("import_file.id"), nullable=False)
    store_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("store.id"), nullable=False)
    report_type: Mapped[str] = mapped_column(String(64), nullable=False)
    period_month: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CREATED")
    previous_active_batch_id: Mapped[int | None] = mapped_column(ID_TYPE, nullable=True)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    success_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmatched_spec_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmapped_column_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    abnormal_amount_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("sys_user.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )


class ImportSheet(Base):
    __tablename__ = "import_sheet"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("import_batch.id"), nullable=False)
    sheet_no: Mapped[int] = mapped_column(Integer, nullable=False)
    sheet_name: Mapped[str] = mapped_column(String(255), nullable=False)
    header_row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    data_start_row_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_cols: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class RawSourceRow(Base):
    __tablename__ = "raw_source_row"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    sheet_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    row_no: Mapped[int] = mapped_column(Integer, nullable=False)
    row_type: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")
    raw_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class RawSourceCell(Base):
    __tablename__ = "raw_source_cell"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    row_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    col_index: Mapped[int] = mapped_column(Integer, nullable=False)
    header_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    original_header: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cell_type: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")
    cell_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    cell_numeric: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    cell_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class StgAmzStdRow(Base):
    __tablename__ = "stg_amz_std_row"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    raw_row_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    store_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    listing_id: Mapped[int | None] = mapped_column(ID_TYPE, nullable=True)
    spec_id: Mapped[int | None] = mapped_column(ID_TYPE, nullable=True)
    asin: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sku: Mapped[str | None] = mapped_column(String(128), nullable=True)
    date_m: Mapped[date | None] = mapped_column(Date, nullable=True)
    models: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gmv: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    payment: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    currency_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    fx_rate_to_usd: Mapped[float | None] = mapped_column(Numeric(18, 6), nullable=True)
    gmv_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    payment_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    marketing_fee_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    cost_platforms_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    total_cost_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    gross_profit_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    estimated_gross_profit_usd: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    payment_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    cost_platforms: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    sales_num: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    sales_net: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    sales_refund: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    fba_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    amz_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    marketing_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    ad_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    coupon_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    refund_man_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    refund_op_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    warehouse_fee_monthly: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    disposal_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    remove_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    inventory: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    inventory_clearance: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    inventory_disposal: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    inventory_remove: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    aged_inv_surcharge_total: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    aged_inv_charged_qty: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    storage_util_surcharge_total: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    storage_util_charged_qty: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    sponsored_prod_charged_qty: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    asin_intl_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    asin_product: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    refund_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    match_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNMATCHED")
    parse_status: Mapped[str] = mapped_column(String(32), nullable=False, default="SUCCESS")
    parse_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )


class ImportBatchAutoListingResult(Base):
    __tablename__ = "import_batch_auto_listing_result"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False, unique=True)
    scanned_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    candidate_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hit_existing_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    executed_by: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
