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
from sqlalchemy.orm import relationship

from app.models.base import Base

ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class Spec(Base):
    __tablename__ = "spec"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    spec_name_std: Mapped[str] = mapped_column(String(128), nullable=False)
    marketplace: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unit_product_cost: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    unit_intl_fee: Mapped[float | None] = mapped_column(Numeric(18, 3), nullable=True)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    rules: Mapped[list["SpecRule"]] = relationship("SpecRule", back_populates="spec")


class SpecRule(Base):
    __tablename__ = "spec_rule"
    __table_args__ = (UniqueConstraint("spec_id", "priority", "pattern_text", name="uk_spec_rule_unique"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    spec_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("spec.id"), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(32), nullable=False)
    pattern_text: Mapped[str] = mapped_column(String(500), nullable=False)
    ignore_case: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    spec: Mapped[Spec] = relationship("Spec", back_populates="rules")
