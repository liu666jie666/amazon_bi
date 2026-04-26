from datetime import datetime

from sqlalchemy import BigInteger
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base

# Keep MySQL BIGINT while allowing SQLite autoincrement in tests.
ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class Store(Base):
    __tablename__ = "store"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    store_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    store_name: Mapped[str] = mapped_column(String(128), nullable=False)
    marketplace: Mapped[str] = mapped_column(String(32), nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    currency_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    owner_user_id: Mapped[int | None] = mapped_column(ID_TYPE, ForeignKey("sys_user.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ENABLED")
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    users: Mapped[list["StoreUser"]] = relationship("StoreUser", back_populates="store")


class StoreUser(Base):
    __tablename__ = "store_user"
    __table_args__ = (UniqueConstraint("store_id", "user_id", name="uk_store_user"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("store.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("sys_user.id"), nullable=False)
    role_in_store: Mapped[str | None] = mapped_column(String(64), nullable=True)
    can_import: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    can_view_finance: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ENABLED")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    store: Mapped[Store] = relationship("Store", back_populates="users")
