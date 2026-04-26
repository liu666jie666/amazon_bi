from typing import Any

from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.import_job import ImportBatch
from app.models.auth import SysUser
from app.models.listing import ProductListing
from app.models.store import Store
from app.models.store import StoreUser


class StoreError(Exception):
    pass


class StoreForbiddenError(Exception):
    pass


def _validate_status(status: str) -> None:
    if status not in {"ENABLED", "DISABLED"}:
        raise StoreError("invalid status")


def create_store(db: Session, payload: dict[str, Any]) -> Store:
    existing = db.scalar(select(Store).where(Store.store_code == payload["store_code"]))
    if existing is not None:
        raise StoreError("store_code already exists")

    if payload.get("owner_user_id") is not None:
        owner = db.scalar(select(SysUser).where(SysUser.id == payload["owner_user_id"]))
        if owner is None:
            raise StoreError("owner user not found")

    _validate_status(payload.get("status", "ENABLED"))

    store = Store(**payload)
    db.add(store)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise StoreError("store_code already exists")
    db.refresh(store)
    return store


def list_stores_for_user(db: Session, user_id: int, roles: list[str]) -> list[Store]:
    if "ADMIN" in roles:
        return list(db.scalars(select(Store).order_by(Store.id.desc())).all())

    stmt = (
        select(Store)
        .join(StoreUser, StoreUser.store_id == Store.id)
        .where(StoreUser.user_id == user_id)
        .where(StoreUser.status == "ENABLED")
        .order_by(Store.id.desc())
    )
    return list(db.scalars(stmt).all())


def get_store_for_user(db: Session, store_id: int, user_id: int, roles: list[str]) -> Store:
    store = db.scalar(select(Store).where(Store.id == store_id))
    if store is None:
        raise StoreError("store not found")

    if "ADMIN" in roles:
        return store

    allowed = db.scalar(
        select(StoreUser.id)
        .where(StoreUser.store_id == store_id)
        .where(StoreUser.user_id == user_id)
        .where(StoreUser.status == "ENABLED")
    )
    if allowed is None:
        raise StoreForbiddenError("forbidden")
    return store


def update_store(db: Session, store: Store, payload: dict[str, Any]) -> Store:
    if payload.get("owner_user_id") is not None:
        owner = db.scalar(select(SysUser).where(SysUser.id == payload["owner_user_id"]))
        if owner is None:
            raise StoreError("owner user not found")

    if "status" in payload and payload["status"] is not None:
        _validate_status(payload["status"])

    for key, value in payload.items():
        setattr(store, key, value)

    db.commit()
    db.refresh(store)
    return store


def delete_store(db: Session, store_id: int) -> None:
    store = db.scalar(select(Store).where(Store.id == store_id))
    if store is None:
        raise StoreError("store not found")

    linked_batch = db.scalar(
        select(ImportBatch.id).where(ImportBatch.store_id == store_id).limit(1)
    )
    if linked_batch is not None:
        raise StoreError("store has import batches, cannot delete")

    linked_listing = db.scalar(
        select(ProductListing.id).where(ProductListing.store_id == store_id).limit(1)
    )
    if linked_listing is not None:
        raise StoreError("store has listings, cannot delete")

    db.execute(delete(StoreUser).where(StoreUser.store_id == store_id))
    try:
        db.delete(store)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise StoreError("store has related data, cannot delete")


def grant_store_user(db: Session, store_id: int, payload: dict[str, Any]) -> StoreUser:
    store = db.scalar(select(Store).where(Store.id == store_id))
    if store is None:
        raise StoreError("store not found")

    user = db.scalar(select(SysUser).where(SysUser.id == payload["user_id"]))
    if user is None:
        raise StoreError("user not found")

    _validate_status(payload.get("status", "ENABLED"))

    existing = db.scalar(
        select(StoreUser)
        .where(StoreUser.store_id == store_id)
        .where(StoreUser.user_id == payload["user_id"])
    )
    if existing is not None:
        raise StoreError("store user already exists")

    mapping = StoreUser(store_id=store_id, **payload)
    db.add(mapping)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise StoreError("store user already exists")
    db.refresh(mapping)
    return mapping


def update_store_user(db: Session, store_id: int, user_id: int, payload: dict[str, Any]) -> StoreUser:
    mapping = db.scalar(
        select(StoreUser)
        .where(StoreUser.store_id == store_id)
        .where(StoreUser.user_id == user_id)
    )
    if mapping is None:
        raise StoreError("store user not found")

    if "status" in payload and payload["status"] is not None:
        _validate_status(payload["status"])

    for key, value in payload.items():
        setattr(mapping, key, value)

    db.commit()
    db.refresh(mapping)
    return mapping


def list_store_users(db: Session, store_id: int) -> list[StoreUser]:
    return list(db.scalars(select(StoreUser).where(StoreUser.store_id == store_id).order_by(StoreUser.id.asc())).all())


def remove_store_user(db: Session, store_id: int, user_id: int) -> None:
    mapping = db.scalar(
        select(StoreUser)
        .where(StoreUser.store_id == store_id)
        .where(StoreUser.user_id == user_id)
    )
    if mapping is None:
        raise StoreError("store user not found")

    db.delete(mapping)
    db.commit()
