from fastapi import APIRouter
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
from app.models.auth import SysUser
from app.models.store import StoreUser
from app.schemas.user_admin import UserCreateRequest
from app.schemas.user_admin import UserRoleAssignRequest
from app.schemas.user_admin import UserStatusPatchRequest
from app.schemas.user_admin import UserStoreAssignRequest
from app.schemas.user_admin import UserUpdateRequest
from app.services.user_admin_service import UserAdminError
from app.services.user_admin_service import assign_user_roles
from app.services.user_admin_service import assign_user_stores
from app.services.user_admin_service import create_user
from app.services.user_admin_service import delete_user
from app.services.user_admin_service import get_current_user_permissions
from app.services.user_admin_service import get_user_detail_aggregate
from app.services.user_admin_service import get_user_store_assignments
from app.services.user_admin_service import list_users
from app.services.user_admin_service import patch_user_status
from app.services.user_admin_service import update_user

router = APIRouter(tags=["user-admin"])


def _user_to_dict(user: SysUser) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "email": user.email,
        "mobile": user.mobile,
        "status": user.status,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None,
    }


def _store_user_to_dict(item: StoreUser) -> dict:
    return {
        "store_id": item.store_id,
        "user_id": item.user_id,
        "role_in_store": item.role_in_store,
        "can_import": item.can_import,
        "can_view_finance": item.can_view_finance,
        "status": item.status,
    }


@router.post("/users", summary="Create User")
def create_user_api(
    request: Request,
    payload: UserCreateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user = create_user(db, payload.model_dump())
    except UserAdminError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_user_to_dict(user), request_id=get_request_id(request))


@router.get("/users", summary="List Users")
def list_user_api(
    request: Request,
    username: str | None = Query(default=None),
    status: str | None = Query(default=None),
    pageNo: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    rows, total = list_users(db, username=username, status=status, page_no=pageNo, page_size=pageSize)
    data = {
        "list": [_user_to_dict(item) for item in rows],
        "total": total,
        "pageNo": pageNo,
        "pageSize": pageSize,
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.get("/users/{user_id}", summary="Get User Detail")
def get_user_detail_api(
    request: Request,
    user_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user, roles, stores = get_user_detail_aggregate(db, user_id)
    except UserAdminError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    data = {
        "user": _user_to_dict(user),
        "roles": roles,
        "stores": [_store_user_to_dict(item) for item in stores],
    }
    return success_response(data=data, request_id=get_request_id(request))


@router.put("/users/{user_id}", summary="Update User")
def update_user_api(
    request: Request,
    user_id: int,
    payload: UserUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user = update_user(db, user_id, payload.model_dump(exclude_unset=True))
    except UserAdminError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data=_user_to_dict(user), request_id=get_request_id(request))


@router.patch("/users/{user_id}/status", summary="Patch User Status")
def patch_user_status_api(
    request: Request,
    user_id: int,
    payload: UserStatusPatchRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user = patch_user_status(db, user_id, payload.status)
    except UserAdminError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_user_to_dict(user), request_id=get_request_id(request))


@router.delete("/users/{user_id}", summary="Delete User")
def delete_user_api(
    request: Request,
    user_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_user(db, user_id)
    except UserAdminError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data={"deleted": True}, request_id=get_request_id(request))


@router.put("/users/{user_id}/roles", summary="Assign User Roles")
def assign_user_roles_api(
    request: Request,
    user_id: int,
    payload: UserRoleAssignRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        roles = assign_user_roles(db, user_id, payload.role_codes)
    except UserAdminError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data={"user_id": user_id, "roles": roles}, request_id=get_request_id(request))


@router.put("/users/{user_id}/stores", summary="Assign User Stores")
def assign_user_stores_api(
    request: Request,
    user_id: int,
    payload: UserStoreAssignRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        stores = assign_user_stores(db, user_id, [item.model_dump() for item in payload.stores])
    except UserAdminError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(
        data={"user_id": user_id, "stores": [_store_user_to_dict(item) for item in stores]},
        request_id=get_request_id(request),
    )


@router.get("/users/{user_id}/stores", summary="Get User Stores")
def get_user_stores_api(
    request: Request,
    user_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        stores = get_user_store_assignments(db, user_id)
    except UserAdminError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(
        data={"user_id": user_id, "stores": [_store_user_to_dict(item) for item in stores]},
        request_id=get_request_id(request),
    )


@router.get("/auth/me/permissions", summary="Current User Permission Aggregate")
def current_user_permissions_api(
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        data = get_current_user_permissions(db, current.user.id, current.roles)
    except UserAdminError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data=data, request_id=get_request_id(request))
