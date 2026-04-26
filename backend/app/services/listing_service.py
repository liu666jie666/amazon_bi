from decimal import Decimal
from typing import Any

from sqlalchemy import delete
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.exc import DataError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import StatementError
from sqlalchemy.orm import Session

from app.models.listing import ProductListing
from app.models.spec import Spec
from app.models.store import Store
from app.models.store import StoreUser

VALID_STATUS = {"ENABLED", "DISABLED"}
VALID_MATCH_STATUS = {
    "UNMATCHED",
    "AUTO_MATCHED",
    "MANUAL_MATCHED",
    "MANUAL_CONFIRMED",
    "MATCH_FAILED",
}
MAX_DECIMAL_INTEGER_PART = 10**15


class ListingError(Exception):
    pass


class ListingNotFoundError(ListingError):
    pass


class ListingValidationError(ListingError):
    pass


class ListingForbiddenError(ListingError):
    pass


def _normalize_decimal(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    normalized = value.quantize(Decimal("0.001"))
    if abs(normalized) >= MAX_DECIMAL_INTEGER_PART:
        raise ListingValidationError("decimal out of range for DECIMAL(18,3)")
    return normalized


def _validate_status(status: str) -> None:
    if status not in VALID_STATUS:
        raise ListingValidationError("invalid status")


def _validate_match_status(status: str) -> None:
    if status not in VALID_MATCH_STATUS:
        raise ListingValidationError("invalid match_status")


def _validate_store_exists(db: Session, store_id: int) -> None:
    store = db.scalar(select(Store.id).where(Store.id == store_id))
    if store is None:
        raise ListingValidationError("store not found")


def _validate_spec_exists(db: Session, spec_id: int | None) -> None:
    if spec_id is None:
        return
    spec = db.scalar(select(Spec.id).where(Spec.id == spec_id))
    if spec is None:
        raise ListingValidationError("spec not found")


def _accessible_store_ids(db: Session, user_id: int, roles: list[str]) -> set[int] | None:
    if "ADMIN" in roles:
        return None
    ids = db.scalars(
        select(StoreUser.store_id)
        .where(StoreUser.user_id == user_id)
        .where(StoreUser.status == "ENABLED")
    ).all()
    return set(ids)


def _validate_listing_payload(db: Session, payload: dict[str, Any], partial: bool = False) -> None:
    if "store_id" in payload and payload["store_id"] is not None:
        _validate_store_exists(db, payload["store_id"])

    if "spec_id" in payload:
        _validate_spec_exists(db, payload.get("spec_id"))

    if "status" in payload and payload["status"] is not None:
        _validate_status(payload["status"])

    if "match_status" in payload and payload["match_status"] is not None:
        _validate_match_status(payload["match_status"])

    for key in ("unit_product_cost", "unit_intl_fee", "weight"):
        if key in payload:
            payload[key] = _normalize_decimal(payload.get(key))

    if partial:
        return

    _validate_status(payload.get("status", "ENABLED"))
    _validate_match_status(payload.get("match_status", "UNMATCHED"))


def create_listing(db: Session, payload: dict[str, Any]) -> ProductListing:
    _validate_listing_payload(db, payload, partial=False)
    listing = ProductListing(**payload)
    db.add(listing)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ListingValidationError("store_id + sku already exists")
    except (DataError, StatementError) as exc:
        db.rollback()
        raise ListingValidationError(f"invalid decimal value: {getattr(exc, 'orig', exc)}")
    db.refresh(listing)
    return listing


def get_listing_for_user(db: Session, listing_id: int, user_id: int, roles: list[str]) -> ProductListing:
    listing = db.scalar(select(ProductListing).where(ProductListing.id == listing_id))
    if listing is None:
        raise ListingNotFoundError("listing not found")

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    if allowed_store_ids is None:
        return listing

    if listing.store_id not in allowed_store_ids:
        raise ListingForbiddenError("forbidden")
    return listing


def list_listings(
    db: Session,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    filters: dict[str, Any],
) -> tuple[list[ProductListing], int]:
    stmt = select(ProductListing)
    count_stmt = select(func.count(ProductListing.id))

    allowed_store_ids = _accessible_store_ids(db, user_id, roles)
    if allowed_store_ids is not None:
        if not allowed_store_ids:
            return [], 0
        stmt = stmt.where(ProductListing.store_id.in_(allowed_store_ids))
        count_stmt = count_stmt.where(ProductListing.store_id.in_(allowed_store_ids))

    if filters.get("store_id") is not None:
        stmt = stmt.where(ProductListing.store_id == filters["store_id"])
        count_stmt = count_stmt.where(ProductListing.store_id == filters["store_id"])
    if filters.get("asin"):
        stmt = stmt.where(ProductListing.asin.like(f"%{filters['asin']}%"))
        count_stmt = count_stmt.where(ProductListing.asin.like(f"%{filters['asin']}%"))
    if filters.get("sku"):
        stmt = stmt.where(ProductListing.sku.like(f"%{filters['sku']}%"))
        count_stmt = count_stmt.where(ProductListing.sku.like(f"%{filters['sku']}%"))
    if filters.get("spec_id") is not None:
        stmt = stmt.where(ProductListing.spec_id == filters["spec_id"])
        count_stmt = count_stmt.where(ProductListing.spec_id == filters["spec_id"])
    if filters.get("match_status"):
        stmt = stmt.where(ProductListing.match_status == filters["match_status"])
        count_stmt = count_stmt.where(ProductListing.match_status == filters["match_status"])

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(ProductListing.id.desc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def update_listing(db: Session, listing: ProductListing, payload: dict[str, Any]) -> ProductListing:
    _validate_listing_payload(db, payload, partial=True)

    for key, value in payload.items():
        setattr(listing, key, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ListingValidationError("store_id + sku already exists")
    except (DataError, StatementError) as exc:
        db.rollback()
        raise ListingValidationError(f"invalid decimal value: {getattr(exc, 'orig', exc)}")
    db.refresh(listing)
    return listing


def delete_listing(db: Session, listing_id: int) -> None:
    listing = db.scalar(select(ProductListing).where(ProductListing.id == listing_id))
    if listing is None:
        raise ListingNotFoundError("listing not found")
    db.delete(listing)
    db.commit()


def batch_update_listings(db: Session, ids: list[int], payload: dict[str, Any]) -> int:
    if not ids:
        raise ListingValidationError("ids cannot be empty")
    if not payload:
        raise ListingValidationError("payload cannot be empty")

    listings = list(
        db.scalars(
            select(ProductListing)
            .where(ProductListing.id.in_(ids))
            .with_for_update()
        ).all()
    )
    if len(listings) != len(set(ids)):
        raise ListingValidationError("listing id not found")

    _validate_listing_payload(db, payload, partial=True)

    for listing in listings:
        for key, value in payload.items():
            setattr(listing, key, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ListingValidationError("store_id + sku already exists")
    except (DataError, StatementError) as exc:
        db.rollback()
        raise ListingValidationError(f"invalid decimal value: {getattr(exc, 'orig', exc)}")

    return len(listings)


def batch_delete_listings(db: Session, ids: list[int]) -> int:
    if not ids:
        raise ListingValidationError("ids cannot be empty")

    unique_ids = list(set(ids))
    existing_ids = set(
        db.scalars(
            select(ProductListing.id)
            .where(ProductListing.id.in_(unique_ids))
            .with_for_update()
        ).all()
    )
    if existing_ids != set(unique_ids):
        raise ListingValidationError("listing id not found")

    result = db.execute(delete(ProductListing).where(ProductListing.id.in_(unique_ids)))
    db.commit()
    return int(result.rowcount or 0)
