from datetime import datetime

from sqlalchemy import BigInteger
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base

ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class ProductListing(Base):
    __tablename__ = "product_listing"
    __table_args__ = (UniqueConstraint("store_id", "sku", name="uk_listing_store_sku"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("store.id"), nullable=False)
    asin: Mapped[str] = mapped_column(String(64), nullable=False)
    sku: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    models_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    spec_id: Mapped[int | None] = mapped_column(ID_TYPE, ForeignKey("spec.id"), nullable=True)
    unit_product_cost: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    unit_intl_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    weight: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    match_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNMATCHED")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ENABLED")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
