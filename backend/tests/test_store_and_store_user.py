from collections.abc import Generator
from datetime import date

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
from app.models.import_job import ImportBatch
from app.models.import_job import ImportFile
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
                SysUserRole(id=100, user_id=admin_user.id, role_id=admin_role.id),
                SysUserRole(id=101, user_id=editor_user.id, role_id=editor_role.id),
                SysUserRole(id=102, user_id=operator_user.id, role_id=operator_role.id),
            ]
        )

        store_seed = Store(
            id=1000,
            store_code="S-1000",
            store_name="Seed Store",
            marketplace="US",
            status="ENABLED",
        )
        db.add(store_seed)
        db.flush()

        db.add(
            StoreUser(
                id=2000,
                store_id=store_seed.id,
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


def test_admin_can_crud_store(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "store_code": "S-NEW-1",
            "store_name": "My New Store",
            "marketplace": "UK",
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    store_id = create_resp.json()["data"]["id"]

    update_resp = client.put(
        f"/api/v1/stores/{store_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"store_name": "My New Store Updated"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["store_name"] == "My New Store Updated"

    delete_resp = client.delete(
        f"/api/v1/stores/{store_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert delete_resp.status_code == 200
    assert delete_resp.json()["data"]["deleted"] is True


def test_admin_can_grant_user_to_store(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    grant_resp = client.post(
        "/api/v1/stores/1000/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "user_id": 12,
            "role_in_store": "VIEWER",
            "can_import": 0,
            "can_view_finance": 1,
            "status": "ENABLED",
        },
    )
    assert grant_resp.status_code == 200
    assert grant_resp.json()["data"]["user_id"] == 12


def test_editor_can_only_access_authorized_stores(client) -> None:
    editor_token = _login(client, "editor", "editor123")
    admin_token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "store_code": "S-NO-AUTH",
            "store_name": "No Auth Store",
            "marketplace": "US",
            "status": "ENABLED",
        },
    )
    no_auth_store_id = create_resp.json()["data"]["id"]

    list_resp = client.get(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert list_resp.status_code == 200
    ids = [item["id"] for item in list_resp.json()["data"]]
    assert 1000 in ids
    assert no_auth_store_id not in ids

    allowed_resp = client.get(
        "/api/v1/stores/1000",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert allowed_resp.status_code == 200

    forbidden_resp = client.get(
        f"/api/v1/stores/{no_auth_store_id}",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert forbidden_resp.status_code == 403
    assert forbidden_resp.json()["code"] == 40300


def test_operator_cannot_create_store_and_gets_403(client) -> None:
    operator_token = _login(client, "operator", "operator123")

    response = client.post(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {operator_token}"},
        json={
            "store_code": "S-OP-1",
            "store_name": "Operator Store",
            "marketplace": "US",
            "status": "ENABLED",
        },
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40300


def test_create_store_with_duplicate_store_code_returns_400(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.post(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "store_code": "S-1000",
            "store_name": "Duplicate Code Store",
            "marketplace": "US",
            "status": "ENABLED",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_grant_duplicate_store_user_returns_400(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.post(
        "/api/v1/stores/1000/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "user_id": 11,
            "role_in_store": "EDITOR",
            "can_import": 1,
            "can_view_finance": 1,
            "status": "ENABLED",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_non_admin_cannot_list_store_users_returns_403(client) -> None:
    editor_token = _login(client, "editor", "editor123")

    response = client.get(
        "/api/v1/stores/1000/users",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40300


def test_create_store_with_invalid_status_returns_400(client) -> None:
    admin_token = _login(client, "admin", "admin123")

    response = client.post(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "store_code": "S-BAD-STATUS",
            "store_name": "Bad Status Store",
            "marketplace": "US",
            "status": "INVALID_STATUS",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_delete_store_with_import_batch_returns_400(client, db_session: Session) -> None:
    admin_token = _login(client, "admin", "admin123")
    db_session.add(
        ImportFile(
            id=999,
            file_name="seed.csv",
            file_ext="csv",
            file_size=4,
            file_hash="seedhash",
            mime_type="text/csv",
            storage_type="DB",
            storage_path=None,
            file_binary=b"seed",
            uploaded_by=10,
        )
    )
    db_session.flush()
    db_session.add(
        ImportBatch(
            id=999,
            file_id=999,
            store_id=1000,
            report_type="FINANCE",
            period_month=date(2026, 3, 1),
            status="FILE_SAVED",
            uploaded_by=10,
        )
    )
    db_session.commit()

    response = client.delete(
        "/api/v1/stores/1000",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000



