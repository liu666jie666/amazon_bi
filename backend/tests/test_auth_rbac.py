from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import deps as auth_deps
from app.core.database import get_db
from app.main import app
from app.models.auth import SysRole
from app.models.auth import SysUser
from app.models.auth import SysUserRole
from app.models.base import Base
from app.security.jwt_utils import hash_password


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    db = TestingSessionLocal()
    try:
        admin_role = SysRole(id=1, role_code="ADMIN", role_name="ADMIN")
        editor_role = SysRole(id=2, role_code="EDITOR", role_name="EDITOR")
        operator_role = SysRole(id=3, role_code="OPERATOR", role_name="OPERATOR")
        db.add_all([admin_role, editor_role, operator_role])
        db.flush()

        admin_user = SysUser(
            id=10,
            username="admin",
            password_hash=hash_password("admin123"),
            real_name="Admin User",
            status="ENABLED",
        )
        editor_user = SysUser(
            id=11,
            username="editor",
            password_hash=hash_password("editor123"),
            real_name="Editor User",
            status="ENABLED",
        )
        disabled_user = SysUser(
            id=12,
            username="disabled",
            password_hash=hash_password("disabled123"),
            real_name="Disabled User",
            status="DISABLED",
        )
        db.add_all([admin_user, editor_user, disabled_user])
        db.flush()

        db.add_all(
            [
                SysUserRole(id=100, user_id=admin_user.id, role_id=admin_role.id),
                SysUserRole(id=101, user_id=editor_user.id, role_id=editor_role.id),
                SysUserRole(id=102, user_id=disabled_user.id, role_id=operator_role.id),
            ]
        )
        db.commit()

        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session: Session):
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    from fastapi.testclient import TestClient

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_login_success_returns_token(client) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["access_token"]
    assert payload["data"]["token_type"] == "Bearer"


def test_login_form_urlencoded_success_returns_token(client) -> None:
    response = client.post(
        "/api/v1/auth/login",
        data={"grant_type": "password", "username": "admin", "password": "admin123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["access_token"]


def test_login_invalid_password_returns_401(client) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong"},
    )
    assert response.status_code == 401
    payload = response.json()
    assert payload["code"] == 40100


def test_login_disabled_user_returns_401(client) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "disabled", "password": "disabled123"},
    )
    assert response.status_code == 401
    payload = response.json()
    assert payload["code"] == 40100


def test_login_with_invalid_password_hash_returns_401(client, db_session: Session) -> None:
    user = db_session.get(SysUser, 10)
    assert user is not None
    user.password_hash = "not-a-valid-hash"
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 401
    payload = response.json()
    assert payload["code"] == 40100


def test_get_current_user_requires_token_returns_401(client) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    payload = response.json()
    assert payload["code"] == 40100


def test_get_current_user_with_token_success(client) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login_response.json()["data"]["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["username"] == "admin"
    assert "ADMIN" in payload["data"]["roles"]


def test_role_permission_forbidden_returns_403(client) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "editor", "password": "editor123"},
    )
    token = login_response.json()["data"]["access_token"]

    response = client.get(
        "/api/v1/auth/admin-only",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    payload = response.json()
    assert payload["code"] == 40300


def test_role_permission_admin_allows_access_returns_200(client) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login_response.json()["data"]["access_token"]

    response = client.get(
        "/api/v1/auth/admin-only",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["allowed"] is True


def test_get_current_user_invalid_token_returns_401(client) -> None:
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert response.status_code == 401
    payload = response.json()
    assert payload["code"] == 40100


def test_role_dependency_unexpected_error_returns_500(client, db_session: Session, monkeypatch) -> None:
    def _raise_unexpected(*_args, **_kwargs):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(auth_deps, "require_any_role", _raise_unexpected)

    from fastapi.testclient import TestClient

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as safe_client:
        login_response = safe_client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        token = login_response.json()["data"]["access_token"]

        response = safe_client.get(
            "/api/v1/auth/admin-only",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 500
        payload = response.json()
        assert payload["code"] == 50000
    app.dependency_overrides.clear()
