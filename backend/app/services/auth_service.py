from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.auth import SysRole
from app.models.auth import SysUser
from app.models.auth import SysUserRole
from app.security.jwt_utils import create_access_token
from app.security.jwt_utils import verify_password

ROLE_CODES = ("ADMIN", "EDITOR", "OPERATOR")


class AuthError(Exception):
    pass


class PermissionDeniedError(Exception):
    pass


def init_default_roles(db: Session) -> None:
    existing_codes = set(db.scalars(select(SysRole.role_code).where(SysRole.role_code.in_(ROLE_CODES))).all())
    for code in ROLE_CODES:
        if code not in existing_codes:
            db.add(SysRole(role_code=code, role_name=code))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()


def authenticate_user(db: Session, username: str, password: str) -> SysUser:
    user = db.scalar(select(SysUser).where(SysUser.username == username))
    if user is None:
        raise AuthError("invalid username or password")
    try:
        matched = verify_password(password, user.password_hash)
    except Exception:
        matched = False
    if not matched:
        raise AuthError("invalid username or password")
    if user.status != "ENABLED":
        raise AuthError("invalid username or password")
    return user


def build_access_token(user: SysUser) -> str:
    return create_access_token(subject=str(user.id))


def get_user_with_roles(db: Session, user_id: int) -> tuple[SysUser | None, list[str]]:
    user = db.scalar(select(SysUser).where(SysUser.id == user_id))
    if user is None:
        return None, []

    role_rows = db.execute(
        select(SysRole.role_code)
        .join(SysUserRole, SysUserRole.role_id == SysRole.id)
        .where(SysUserRole.user_id == user_id)
    ).all()
    roles = [row[0] for row in role_rows]
    return user, roles


def require_any_role(user_roles: list[str], allowed_roles: set[str]) -> None:
    if not any(role in allowed_roles for role in user_roles):
        raise PermissionDeniedError("forbidden")
