from decimal import Decimal

from fastapi import APIRouter
from fastapi import Body
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.api.deps import get_current_user
from app.api.deps import role_required
from app.core.database import get_db
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.models.listing import ProductListing
from app.schemas.listing import ListingBatchDeleteRequest
from app.schemas.listing import ListingBatchUpdateRequest
from app.schemas.listing import ListingCreateRequest
from app.schemas.listing import ListingUpdateRequest
from app.services.listing_service import ListingForbiddenError
from app.services.listing_service import ListingNotFoundError
from app.services.listing_service import ListingValidationError
from app.services.listing_service import batch_delete_listings
from app.services.listing_service import batch_update_listings
from app.services.listing_service import create_listing
from app.services.listing_service import delete_listing
from app.services.listing_service import get_listing_for_user
from app.services.listing_service import list_listings
from app.services.listing_service import update_listing

router = APIRouter(prefix="/listings", tags=["listing"])


def _decimal_to_str(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format(value, "f")


def _listing_to_dict(item: ProductListing) -> dict:
    return {
        "id": item.id,
        "store_id": item.store_id,
        "asin": item.asin,
        "sku": item.sku,
        "title": item.title,
        "models_raw": item.models_raw,
        "spec_id": item.spec_id,
        "unit_product_cost": _decimal_to_str(item.unit_product_cost),
        "unit_intl_fee": _decimal_to_str(item.unit_intl_fee),
        "weight": _decimal_to_str(item.weight),
        "match_status": item.match_status,
        "status": item.status,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


@router.post("", summary="Create Listing")
def create_listing_api(
    request: Request,
    payload: ListingCreateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = create_listing(db, payload.model_dump())
    except ListingValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_listing_to_dict(item), request_id=get_request_id(request))


@router.get("", summary="List Listings")
def list_listing_api(
    request: Request,
    storeId: int | None = Query(default=None),
    asin: str | None = Query(default=None),
    sku: str | None = Query(default=None),
    specId: int | None = Query(default=None),
    matchStatus: str | None = Query(default=None),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows, total = list_listings(
        db,
        current.user.id,
        current.roles,
        page_no=pageNo,
        page_size=pageSize,
        filters={
            "store_id": storeId,
            "asin": asin,
            "sku": sku,
            "spec_id": specId,
            "match_status": matchStatus,
        },
    )

    data = {
        "list": [_listing_to_dict(item) for item in rows],
        "total": total,
        "pageNo": pageNo,
        "pageSize": pageSize,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.put("/batch", summary="Batch Update Listing")
def batch_update_listing_api(
    request: Request,
    payload: ListingBatchUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    data = payload.model_dump(exclude_unset=True)
    ids = data.pop("ids")

    try:
        affected = batch_update_listings(db, ids=ids, payload=data)
    except ListingValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data={"updated": affected}, request_id=get_request_id(request))


@router.delete("/batch", summary="Batch Delete Listing")
def batch_delete_listing_api(
    request: Request,
    payload: ListingBatchDeleteRequest = Body(...),
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        affected = batch_delete_listings(db, ids=payload.ids)
    except ListingValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data={"deleted": affected}, request_id=get_request_id(request))


@router.get("/{listing_id}", summary="Get Listing")
def get_listing_api(
    request: Request,
    listing_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = get_listing_for_user(db, listing_id, current.user.id, current.roles)
    except ListingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ListingForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    return success_response(data=_listing_to_dict(item), request_id=get_request_id(request))


@router.put("/{listing_id}", summary="Update Listing")
def update_listing_api(
    request: Request,
    listing_id: int,
    payload: ListingUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        item = get_listing_for_user(db, listing_id, 0, ["ADMIN"])
        updated = update_listing(db, item, payload.model_dump(exclude_unset=True))
    except ListingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ListingValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_listing_to_dict(updated), request_id=get_request_id(request))


@router.delete("/{listing_id}", summary="Delete Listing")
def delete_listing_api(
    request: Request,
    listing_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_listing(db, listing_id)
    except ListingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data={"deleted": True}, request_id=get_request_id(request))
