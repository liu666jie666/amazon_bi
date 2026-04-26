from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.auth import SysRole
from app.models.auth import SysUser
from app.models.auth import SysUserRole
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password


class UserAdminError(Exception):
    pass


def _validate_status(status: str) -> None:
    if status not in {"ENABLED", "DISABLED"}:
        raise UserAdminError("invalid status")


def create_user(db: Session, payload: dict[str, Any]) -> SysUser:
    existing = db.scalar(select(SysUser).where(SysUser.username == payload["username"]))
    if existing is not None:
        raise UserAdminError("username already exists")

    _validate_status(payload.get("status", "ENABLED"))
    user = SysUser(
        username=payload["username"],
        password_hash=hash_password(payload["password"]),
        real_name=payload.get("real_name"),
        email=payload.get("email"),
        mobile=payload.get("mobile"),
        status=payload.get("status", "ENABLED"),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise UserAdminError("username already exists")
    db.refresh(user)
    return user


def update_user(db: Session, user_id: int, payload: dict[str, Any]) -> SysUser:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    if "password" in payload and payload["password"]:
        user.password_hash = hash_password(payload["password"])

    for key in ["real_name", "email", "mobile"]:
        if key in payload:
            setattr(user, key, payload[key])

    db.commit()
    db.refresh(user)
    return user


def patch_user_status(db: Session, user_id: int, status: str) -> SysUser:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    _validate_status(status)
    user.status = status
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int) -> None:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    db.execute(update(Store).where(Store.owner_user_id == user_id).values(owner_user_id=None))
    db.execute(delete(SysUserRole).where(SysUserRole.user_id == user_id))
    db.execute(delete(StoreUser).where(StoreUser.user_id == user_id))
    db.delete(user)
    db.commit()


def assign_user_roles(db: Session, user_id: int, role_codes: Sequence[str]) -> list[str]:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    clean_codes = sorted(set(role_codes))
    if not clean_codes:
        raise UserAdminError("role_codes cannot be empty")

    valid_roles = list(db.scalars(select(SysRole).where(SysRole.role_code.in_(clean_codes))).all())
    if len(valid_roles) != len(clean_codes):
        raise UserAdminError("invalid role code")

    db.execute(delete(SysUserRole).where(SysUserRole.user_id == user_id))
    for role in valid_roles:
        db.add(SysUserRole(user_id=user_id, role_id=role.id))
    db.commit()
    return [item.role_code for item in valid_roles]


def assign_user_stores(db: Session, user_id: int, stores: Sequence[dict[str, Any]]) -> list[StoreUser]:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    store_ids = [item["store_id"] for item in stores]
    if len(store_ids) != len(set(store_ids)):
        raise UserAdminError("duplicate store_id")

    if store_ids:
        valid_store_ids = set(db.scalars(select(Store.id).where(Store.id.in_(store_ids))).all())
        if len(valid_store_ids) != len(store_ids):
            raise UserAdminError("store not found")

    db.execute(delete(StoreUser).where(StoreUser.user_id == user_id))
    for item in stores:
        _validate_status(item.get("status", "ENABLED"))
        db.add(
            StoreUser(
                store_id=item["store_id"],
                user_id=user_id,
                role_in_store=item.get("role_in_store"),
                can_import=item.get("can_import", 0),
                can_view_finance=item.get("can_view_finance", 1),
                status=item.get("status", "ENABLED"),
            )
        )
    db.commit()

    return list(db.scalars(select(StoreUser).where(StoreUser.user_id == user_id).order_by(StoreUser.store_id.asc())).all())


def get_user_store_assignments(db: Session, user_id: int) -> list[StoreUser]:
    user = db.scalar(select(SysUser.id).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    return list(db.scalars(select(StoreUser).where(StoreUser.user_id == user_id).order_by(StoreUser.store_id.asc())).all())


def list_users(
    db: Session,
    username: str | None,
    status: str | None,
    page_no: int,
    page_size: int,
) -> tuple[list[SysUser], int]:
    stmt = select(SysUser)
    count_stmt = select(func.count()).select_from(SysUser)

    if username:
        stmt = stmt.where(SysUser.username.like(f"%{username}%"))
        count_stmt = count_stmt.where(SysUser.username.like(f"%{username}%"))
    if status:
        stmt = stmt.where(SysUser.status == status)
        count_stmt = count_stmt.where(SysUser.status == status)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(SysUser.id.desc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def get_user_detail_aggregate(db: Session, user_id: int) -> tuple[SysUser, list[str], list[StoreUser]]:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    role_codes = [
        row[0]
        for row in db.execute(
            select(SysRole.role_code)
            .join(SysUserRole, SysUserRole.role_id == SysRole.id)
            .where(SysUserRole.user_id == user_id)
            .order_by(SysRole.role_code.asc())
        ).all()
    ]

    stores = list(
        db.scalars(
            select(StoreUser)
            .where(StoreUser.user_id == user_id)
            .order_by(StoreUser.store_id.asc())
        ).all()
    )

    return user, role_codes, stores


def get_current_user_permissions(db: Session, user_id: int, roles: list[str]) -> dict[str, Any]:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        raise UserAdminError("user not found")

    is_admin = "ADMIN" in roles
    if is_admin:
        stores = list(db.scalars(select(Store).where(Store.status == "ENABLED").order_by(Store.id.asc())).all())
        store_list = [
            {
                "store_id": item.id,
                "store_code": item.store_code,
                "store_name": item.store_name,
                "status": item.status,
            }
            for item in stores
        ]
    else:
        mappings = list(
            db.scalars(
                select(StoreUser)
                .where(StoreUser.user_id == user_id)
                .where(StoreUser.status == "ENABLED")
                .order_by(StoreUser.store_id.asc())
            ).all()
        )
        store_ids = [item.store_id for item in mappings]
        store_map = {
            item.id: item
            for item in db.scalars(select(Store).where(Store.id.in_(store_ids))).all()
        } if store_ids else {}
        store_list = [
            {
                "store_id": item.store_id,
                "store_code": store_map[item.store_id].store_code if item.store_id in store_map else None,
                "store_name": store_map[item.store_id].store_name if item.store_id in store_map else None,
                "currency_code": store_map[item.store_id].currency_code if item.store_id in store_map else None,
                "role_in_store": item.role_in_store,
                "can_import": item.can_import,
                "can_view_finance": item.can_view_finance,
                "status": item.status,
            }
            for item in mappings
        ]

    return {
        "user": {
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "email": user.email,
            "mobile": user.mobile,
            "status": user.status,
        },
        "roles": sorted(roles),
        "stores": store_list,
        "is_admin": is_admin,
        "scope_summary": {
            "store_scope": "ALL" if is_admin else "ASSIGNED",
            "store_count": len(store_list),
        },
    }
