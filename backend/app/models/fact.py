from datetime import date
from datetime import datetime

from sqlalchemy import BigInteger
from sqlalchemy import Date
from sqlalchemy import DateTime
from sqlalchemy import Integer
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base

ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class FactProductMonth(Base):
    __tablename__ = "fact_product_month"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    store_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    period_month: Mapped[date] = mapped_column(Date, nullable=False)
    asin: Mapped[str] = mapped_column(String(32), nullable=False)
    sku: Mapped[str] = mapped_column(String(128), nullable=False)
    listing_id: Mapped[int | None] = mapped_column(ID_TYPE, nullable=True)
    spec_id: Mapped[int | None] = mapped_column(ID_TYPE, nullable=True)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)

    gmv: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    payment: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    cost_platforms: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    sales_num: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    sales_net: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    sales_refund: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    fba_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    amz_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    marketing_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    ad_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    inventory: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    inventory_clearance: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    inventory_disposal: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    inventory_remove: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    aged_inv_surcharge_total: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    aged_inv_charged_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    storage_util_surcharge_total: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    storage_util_charged_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    sponsored_prod_charged_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)

    unit_product_cost: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    unit_intl_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    cost_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    total_product_cost: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    total_intl_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    total_cost: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    gross_profit: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    estimated_gross_profit: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)

    payment_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    profit_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    refund_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    marketing_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    avg_order_price: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    inventory_gmv_ratio: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    turnover_months: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    disposal_inventory_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    cost_gmv_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    ad_gmv_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)

    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_deleted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )


class FactStoreMonth(Base):
    __tablename__ = "fact_store_month"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    store_id: Mapped[int] = mapped_column(ID_TYPE, nullable=False)
    period_month: Mapped[date] = mapped_column(Date, nullable=False)

    gmv: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    payment: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    cost_platforms: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    sales_num: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    inventory: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    inventory_disposal: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    aged_inv_surcharge_total: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    aged_inv_charged_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    storage_util_surcharge_total: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    storage_util_charged_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    sponsored_prod_charged_qty: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    total_product_cost: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    total_intl_fee: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    total_cost: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    gross_profit: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)
    estimated_gross_profit: Mapped[float] = mapped_column(Numeric(18, 3), nullable=False, default=0)

    payment_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    profit_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    refund_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    marketing_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    avg_order_price: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    inventory_gmv_ratio: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    turnover_months: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    disposal_inventory_rate: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)

    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_deleted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
