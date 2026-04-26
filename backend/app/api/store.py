from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.api.deps import get_current_user
from app.api.deps import role_required
from app.core.config import get_settings
from app.core.database import get_db
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.models.store import Store
from app.models.store import StoreUser
from app.schemas.store import StoreCreateRequest
from app.schemas.store import StoreCleanRequest
from app.schemas.store import StoreGrantRequest
from app.schemas.store import StoreGrantUpdateRequest
from app.schemas.store import StoreUpdateRequest
from app.services.store_cleanup_service import StoreCleanupError
from app.services.store_cleanup_service import clean_store_data
from app.services.store_service import StoreError
from app.services.store_service import StoreForbiddenError
from app.services.store_service import create_store
from app.services.store_service import delete_store
from app.services.store_service import get_store_for_user
from app.services.store_service import grant_store_user
from app.services.store_service import list_store_users
from app.services.store_service import list_stores_for_user
from app.services.store_service import remove_store_user
from app.services.store_service import update_store
from app.services.store_service import update_store_user
from app.services.task_service import run_tracked_task

router = APIRouter(prefix="/stores", tags=["store"])
settings = get_settings()


def _store_to_dict(store: Store) -> dict:
    return {
        "id": store.id,
        "store_code": store.store_code,
        "store_name": store.store_name,
        "marketplace": store.marketplace,
        "country_code": store.country_code,
        "currency_code": store.currency_code,
        "timezone": store.timezone,
        "owner_user_id": store.owner_user_id,
        "status": store.status,
        "remark": store.remark,
    }


def _store_user_to_dict(store_user: StoreUser) -> dict:
    return {
        "id": store_user.id,
        "store_id": store_user.store_id,
        "user_id": store_user.user_id,
        "role_in_store": store_user.role_in_store,
        "can_import": store_user.can_import,
        "can_view_finance": store_user.can_view_finance,
        "status": store_user.status,
    }


@router.post("", summary="Create Store")
def create_store_api(
    request: Request,
    payload: StoreCreateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        store = create_store(db, payload.model_dump())
    except StoreError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_store_to_dict(store), request_id=get_request_id(request))


@router.get("", summary="List Stores")
def list_store_api(
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    stores = list_stores_for_user(db, current.user.id, current.roles)
    return success_response(
        data=[_store_to_dict(item) for item in stores],
        request_id=get_request_id(request),
    )


@router.get("/{store_id}", summary="Get Store")
def get_store_api(
    request: Request,
    store_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        store = get_store_for_user(db, store_id, current.user.id, current.roles)
    except StoreForbiddenError:
        raise HTTPException(status_code=403, detail="forbidden")
    except StoreError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data=_store_to_dict(store), request_id=get_request_id(request))


@router.put("/{store_id}", summary="Update Store")
def update_store_api(
    request: Request,
    store_id: int,
    payload: StoreUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    store = db.get(Store, store_id)
    if store is None:
        raise HTTPException(status_code=404, detail="store not found")

    data = payload.model_dump(exclude_unset=True)
    try:
        updated = update_store(db, store, data)
    except StoreError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_store_to_dict(updated), request_id=get_request_id(request))


@router.delete("/{store_id}", summary="Delete Store")
def delete_store_api(
    request: Request,
    store_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_store(db, store_id)
    except StoreError as exc:
        message = str(exc)
        if message == "store not found":
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=400, detail=message)

    return success_response(data={"deleted": True}, request_id=get_request_id(request))


@router.post("/{store_id}/users", summary="Grant Store User")
def grant_store_user_api(
    request: Request,
    store_id: int,
    payload: StoreGrantRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        mapping = grant_store_user(db, store_id, payload.model_dump())
    except StoreError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_store_user_to_dict(mapping), request_id=get_request_id(request))


@router.get("/{store_id}/users", summary="List Store Users")
def list_store_user_api(
    request: Request,
    store_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    mappings = list_store_users(db, store_id)
    return success_response(
        data=[_store_user_to_dict(item) for item in mappings],
        request_id=get_request_id(request),
    )


@router.put("/{store_id}/users/{user_id}", summary="Update Store User")
def update_store_user_api(
    request: Request,
    store_id: int,
    user_id: int,
    payload: StoreGrantUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    data = payload.model_dump(exclude_unset=True)
    try:
        mapping = update_store_user(db, store_id, user_id, data)
    except StoreError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data=_store_user_to_dict(mapping), request_id=get_request_id(request))


@router.delete("/{store_id}/users/{user_id}", summary="Remove Store User")
def remove_store_user_api(
    request: Request,
    store_id: int,
    user_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        remove_store_user(db, store_id, user_id)
    except StoreError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data={"deleted": True}, request_id=get_request_id(request))


@router.post("/{store_id}/clean", summary="Clean Store Data")
def clean_store_api(
    request: Request,
    store_id: int,
    payload: StoreCleanRequest,
    current: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    if payload.delete_store and not settings.store_cleanup_allow_delete_store:
        raise HTTPException(status_code=400, detail="delete_store is disabled by config")
    try:
        task, result = run_tracked_task(
            db,
            task_type="STORE_CLEAN",
            biz_id=store_id,
            created_by=current.user.id,
            request_data={"store_id": store_id, "delete_store": payload.delete_store},
            runner=lambda: clean_store_data(
                db,
                store_id=store_id,
                delete_store=payload.delete_store,
            ),
        )
    except StoreCleanupError as exc:
        message = str(exc)
        if message == "store not found":
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=400, detail=message)
    except StoreError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return success_response(
        data={"task_id": task.id, "task_status": task.status, "result": result},
        request_id=get_request_id(request),
    )
