from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import get_db
from app.main import app
from app.models.auth import SysRole
from app.models.auth import SysUser
from app.models.auth import SysUserRole
from app.models.base import Base
from app.models.store import Store
from app.models.store import StoreUser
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

        admin_user = SysUser(id=10, username="admin", password_hash=hash_password("admin123"), status="ENABLED")
        editor_user = SysUser(id=11, username="editor", password_hash=hash_password("editor123"), status="ENABLED")
        operator_user = SysUser(id=12, username="operator", password_hash=hash_password("operator123"), status="ENABLED")
        db.add_all([admin_user, editor_user, operator_user])
        db.flush()

        db.add_all(
            [
                SysUserRole(id=101, user_id=admin_user.id, role_id=admin_role.id),
                SysUserRole(id=102, user_id=editor_user.id, role_id=editor_role.id),
                SysUserRole(id=103, user_id=operator_user.id, role_id=operator_role.id),
            ]
        )

        store_1 = Store(id=1, store_code="S-100", store_name="Store 100", marketplace="US", status="ENABLED")
        store_2 = Store(id=2, store_code="S-200", store_name="Store 200", marketplace="UK", status="ENABLED")
        db.add_all([store_1, store_2])
        db.flush()

        db.add(
            StoreUser(
                store_id=store_1.id,
                user_id=editor_user.id,
                role_in_store="EDITOR",
                can_import=1,
                can_view_finance=1,
                status="ENABLED",
            )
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


def _login(client, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


def test_01_admin_create_user_success(client) -> None:
    token = _login(client, "admin", "admin123")
    response = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "username": "newuser",
            "password": "newuser123",
            "real_name": "New User",
            "status": "ENABLED",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["username"] == "newuser"


def test_02_duplicate_username_create_failed(client) -> None:
    token = _login(client, "admin", "admin123")
    response = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "username": "admin",
            "password": "whatever123",
            "real_name": "Dup",
            "status": "ENABLED",
        },
    )
    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == 40000


def test_03_admin_update_user_success(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "username": "update_user",
            "password": "update123",
            "real_name": "Before",
            "status": "ENABLED",
        },
    )
    user_id = create_resp.json()["data"]["id"]

    response = client.put(
        f"/api/v1/users/{user_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"real_name": "After"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["real_name"] == "After"


def test_04_admin_disable_user_success(client) -> None:
    token = _login(client, "admin", "admin123")

    response = client.patch(
        "/api/v1/users/11/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "DISABLED"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "DISABLED"


def test_05_disabled_user_access_protected_failed(client) -> None:
    admin_token = _login(client, "admin", "admin123")
    editor_token = _login(client, "editor", "editor123")

    patch_resp = client.patch(
        "/api/v1/users/11/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "DISABLED"},
    )
    assert patch_resp.status_code == 200

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == 40100


def test_06_admin_assign_roles_success(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.put(
        "/api/v1/users/12/roles",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role_codes": ["EDITOR", "OPERATOR"]},
    )
    assert response.status_code == 200
    roles = sorted(response.json()["data"]["roles"])
    assert roles == ["EDITOR", "OPERATOR"]


def test_07_admin_assign_stores_success(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.put(
        "/api/v1/users/12/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "stores": [
                {"store_id": 1, "can_import": 0, "can_view_finance": 1, "status": "ENABLED"},
                {"store_id": 2, "can_import": 1, "can_view_finance": 1, "status": "ENABLED"},
            ]
        },
    )
    assert response.status_code == 200
    assert len(response.json()["data"]["stores"]) == 2


def test_08_user_detail_aggregate_contains_roles_and_stores(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    client.put(
        "/api/v1/users/12/roles",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role_codes": ["OPERATOR"]},
    )
    client.put(
        "/api/v1/users/12/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"stores": [{"store_id": 2, "status": "ENABLED"}]},
    )

    response = client.get(
        "/api/v1/users/12",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["roles"] == ["OPERATOR"]
    assert payload["data"]["stores"][0]["store_id"] == 2


def test_09_auth_me_permissions_returns_roles_and_stores(client) -> None:
    admin_token = _login(client, "admin", "admin123")
    editor_token = _login(client, "editor", "editor123")

    response_editor = client.get(
        "/api/v1/auth/me/permissions",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert response_editor.status_code == 200
    editor_data = response_editor.json()["data"]
    assert editor_data["is_admin"] is False
    assert editor_data["roles"] == ["EDITOR"]
    assert len(editor_data["stores"]) == 1

    response_admin = client.get(
        "/api/v1/auth/me/permissions",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response_admin.status_code == 200
    admin_data = response_admin.json()["data"]
    assert admin_data["is_admin"] is True
    assert admin_data["scope_summary"]["store_scope"] == "ALL"


def test_10_non_admin_access_user_management_returns_403(client) -> None:
    token = _login(client, "editor", "editor123")

    response = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40300


def test_11_unauthorized_access_returns_401(client) -> None:
    response = client.get("/api/v1/users")
    assert response.status_code == 401
    assert response.json()["code"] == 40100


def test_12_non_admin_patch_user_status_returns_403(client) -> None:
    token = _login(client, "editor", "editor123")

    response = client.patch(
        "/api/v1/users/12/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "DISABLED"},
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40300


def test_13_assign_user_stores_with_invalid_status_returns_400(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.put(
        "/api/v1/users/12/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"stores": [{"store_id": 1, "status": "INVALID_STATUS"}]},
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_14_assign_user_stores_with_duplicate_store_id_returns_400(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.put(
        "/api/v1/users/12/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "stores": [
                {"store_id": 1, "status": "ENABLED"},
                {"store_id": 1, "status": "ENABLED"},
            ]
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_15_delete_store_owner_user_should_not_break_foreign_key(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "store_code": "S-OWNER-1",
            "store_name": "Owned Store",
            "marketplace": "US",
            "owner_user_id": 12,
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200

    delete_resp = client.delete(
        "/api/v1/users/12",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert delete_resp.status_code == 200

    store_resp = client.get(
        f"/api/v1/stores/{create_resp.json()['data']['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert store_resp.status_code == 200
    assert store_resp.json()["data"]["owner_user_id"] is None
