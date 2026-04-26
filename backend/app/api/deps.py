from typing import Callable

from fastapi import Depends
from fastapi import HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.auth import SysUser
from app.security.jwt_utils import TokenError
from app.security.jwt_utils import decode_access_token
from app.services.auth_service import PermissionDeniedError
from app.services.auth_service import get_user_with_roles
from app.services.auth_service import require_any_role

settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/login")


class CurrentUser:
    def __init__(self, user: SysUser, roles: list[str]) -> None:
        self.user = user
        self.roles = roles


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> CurrentUser:
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", "0"))
    except (ValueError, TokenError):
        raise HTTPException(status_code=401, detail="unauthorized")

    user, roles = get_user_with_roles(db, user_id)
    if user is None or user.status != "ENABLED":
        raise HTTPException(status_code=401, detail="unauthorized")
    return CurrentUser(user=user, roles=roles)


def role_required(*allowed_roles: str) -> Callable:
    allowed = set(allowed_roles)

    def dependency(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        try:
            require_any_role(current.roles, allowed)
        except PermissionDeniedError:
            raise HTTPException(status_code=403, detail="forbidden")
        return current

    return dependency
