from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.api.deps import get_current_user
from app.api.deps import role_required
from app.core.database import get_db
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.services.auth_service import AuthError
from app.services.auth_service import authenticate_user
from app.services.auth_service import build_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


def _extract_login_credentials(content_type: str, body: object) -> tuple[str | None, str | None]:
    if not isinstance(body, dict):
        return None, None
    username = body.get("username")
    password = body.get("password")
    return (str(username) if username is not None else None, str(password) if password is not None else None)


@router.post("/login", summary="Login")
async def login(request: Request, db: Session = Depends(get_db)) -> dict:
    content_type = (request.headers.get("content-type") or "").lower()

    input_username: str | None = None
    input_password: str | None = None

    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form_data = await request.form()
        input_username = form_data.get("username")
        input_password = form_data.get("password")
    else:
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        input_username, input_password = _extract_login_credentials(content_type, payload)

    if not input_username or not input_password:
        raise HTTPException(status_code=422, detail="validation error")

    try:
        user = authenticate_user(db, input_username, input_password)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))

    token = build_access_token(user)
    return success_response(
        data={
            "access_token": token,
            "token_type": "Bearer",
        },
        request_id=get_request_id(request),
    )


@router.get("/me", summary="Get Current User")
def get_me(request: Request, current: CurrentUser = Depends(get_current_user)) -> dict:
    return success_response(
        data={
            "id": current.user.id,
            "username": current.user.username,
            "real_name": current.user.real_name,
            "roles": current.roles,
        },
        request_id=get_request_id(request),
    )


@router.get("/admin-only", summary="Admin Only Demo")
def admin_only(request: Request, _current: CurrentUser = Depends(role_required("ADMIN"))) -> dict:
    return success_response(
        data={"allowed": True},
        request_id=get_request_id(request),
    )
