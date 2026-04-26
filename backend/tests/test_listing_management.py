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
from app.models.listing import ProductListing
from app.models.spec import Spec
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
        roles = [
            SysRole(id=1, role_code="ADMIN", role_name="ADMIN"),
            SysRole(id=2, role_code="EDITOR", role_name="EDITOR"),
            SysRole(id=3, role_code="OPERATOR", role_name="OPERATOR"),
        ]
        db.add_all(roles)
        db.flush()

        users = [
            SysUser(id=10, username="admin", password_hash=hash_password("admin123"), status="ENABLED"),
            SysUser(id=11, username="editor", password_hash=hash_password("editor123"), status="ENABLED"),
            SysUser(id=12, username="operator", password_hash=hash_password("operator123"), status="ENABLED"),
        ]
        db.add_all(users)
        db.flush()

        db.add_all(
            [
                SysUserRole(id=101, user_id=10, role_id=1),
                SysUserRole(id=102, user_id=11, role_id=2),
                SysUserRole(id=103, user_id=12, role_id=3),
            ]
        )

        stores = [
            Store(id=1, store_code="S-1", store_name="Store 1", marketplace="US", status="ENABLED"),
            Store(id=2, store_code="S-2", store_name="Store 2", marketplace="UK", status="ENABLED"),
        ]
        db.add_all(stores)
        db.flush()

        db.add_all(
            [
                StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"),
                StoreUser(id=202, store_id=2, user_id=12, status="ENABLED"),
            ]
        )

        db.add_all(
            [
                Spec(id=100, spec_name_std="16x20", marketplace="US", priority=1, is_active=1),
                Spec(id=101, spec_name_std="24x36", marketplace="US", priority=2, is_active=1),
            ]
        )
        db.flush()

        db.add_all(
            [
                ProductListing(
                    id=1000,
                    store_id=1,
                    asin="ASIN-1",
                    sku="SKU-1",
                    title="Listing One",
                    spec_id=100,
                    match_status="UNMATCHED",
                    status="ENABLED",
                ),
                ProductListing(
                    id=1001,
                    store_id=2,
                    asin="ASIN-2",
                    sku="SKU-2",
                    title="Listing Two",
                    match_status="MATCH_FAILED",
                    status="ENABLED",
                ),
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


def _login(client, username: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


def test_admin_can_create_and_query_listing_with_filters(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-NEW",
            "sku": "SKU-NEW",
            "title": "Listing New",
            "spec_id": 100,
            "unit_product_cost": "11.2345",
            "unit_intl_fee": "1.8899",
            "weight": "0.5111",
            "match_status": "UNMATCHED",
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    listing_id = create_resp.json()["data"]["id"]

    list_resp = client.get(
        "/api/v1/listings?pageNo=1&pageSize=10&storeId=1&asin=ASIN-NEW&sku=SKU-NEW&specId=100&matchStatus=UNMATCHED",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    payload = list_resp.json()["data"]
    assert payload["total"] >= 1
    assert payload["pageNo"] == 1
    assert payload["pageSize"] == 10
    assert any(item["id"] == listing_id for item in payload["list"])


def test_store_permission_filter_effective_for_non_admin(client) -> None:
    token = _login(client, "editor", "editor123")

    list_resp = client.get(
        "/api/v1/listings?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    rows = list_resp.json()["data"]["list"]
    assert len(rows) == 1
    assert rows[0]["store_id"] == 1

    forbidden = client.get(
        "/api/v1/listings/1001",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == 40300


def test_admin_batch_update_and_batch_delete_success(client) -> None:
    token = _login(client, "admin", "admin123")

    create_1 = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={"store_id": 1, "asin": "ASIN-B1", "sku": "SKU-B1", "title": "B1", "status": "ENABLED"},
    )
    create_2 = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={"store_id": 1, "asin": "ASIN-B2", "sku": "SKU-B2", "title": "B2", "status": "ENABLED"},
    )
    assert create_1.status_code == 200
    assert create_2.status_code == 200

    id1 = create_1.json()["data"]["id"]
    id2 = create_2.json()["data"]["id"]

    batch_update = client.put(
        "/api/v1/listings/batch",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "ids": [id1, id2],
            "match_status": "MANUAL_MATCHED",
            "status": "DISABLED",
            "unit_product_cost": "8.888",
        },
    )
    assert batch_update.status_code == 200
    assert batch_update.json()["data"]["updated"] == 2

    query = client.get(
        "/api/v1/listings?pageNo=1&pageSize=20&matchStatus=MANUAL_MATCHED",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert query.status_code == 200
    updated_ids = {item["id"] for item in query.json()["data"]["list"]}
    assert id1 in updated_ids and id2 in updated_ids

    batch_delete = client.request(
        "DELETE",
        "/api/v1/listings/batch",
        headers={"Authorization": f"Bearer {token}"},
        json={"ids": [id1, id2]},
    )
    assert batch_delete.status_code == 200
    assert batch_delete.json()["data"]["deleted"] == 2


def test_non_admin_cannot_write_listing(client) -> None:
    token = _login(client, "editor", "editor123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={"store_id": 1, "asin": "A", "sku": "S", "title": "T", "status": "ENABLED"},
    )
    assert create_resp.status_code == 403
    assert create_resp.json()["code"] == 40300

    batch_resp = client.put(
        "/api/v1/listings/batch",
        headers={"Authorization": f"Bearer {token}"},
        json={"ids": [1000], "status": "DISABLED"},
    )
    assert batch_resp.status_code == 403
    assert batch_resp.json()["code"] == 40300


def test_duplicate_store_sku_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")

    response = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-X",
            "sku": "SKU-1",
            "title": "dup",
            "status": "ENABLED",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_listing_spec_relation_create_with_valid_and_invalid_spec(client) -> None:
    token = _login(client, "admin", "admin123")

    ok_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-SPEC-OK",
            "sku": "SKU-SPEC-OK",
            "title": "spec ok",
            "spec_id": 100,
            "status": "ENABLED",
        },
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["data"]["spec_id"] == 100

    bad_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-SPEC-BAD",
            "sku": "SKU-SPEC-BAD",
            "title": "spec bad",
            "spec_id": 99999,
            "status": "ENABLED",
        },
    )
    assert bad_resp.status_code == 400
    assert bad_resp.json()["code"] == 40000


def test_listing_spec_relation_update_spec_id_success(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-SPEC-UPD",
            "sku": "SKU-SPEC-UPD",
            "title": "spec update",
            "spec_id": 100,
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    listing_id = create_resp.json()["data"]["id"]

    update_resp = client.put(
        f"/api/v1/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"spec_id": 101},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["spec_id"] == 101


def test_admin_can_update_single_listing_fields(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-UPD-1",
            "sku": "SKU-UPD-1",
            "title": "before update",
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    listing_id = create_resp.json()["data"]["id"]

    update_resp = client.put(
        f"/api/v1/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "after update", "match_status": "MANUAL_MATCHED", "status": "DISABLED"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["title"] == "after update"
    assert update_resp.json()["data"]["match_status"] == "MANUAL_MATCHED"
    assert update_resp.json()["data"]["status"] == "DISABLED"


def test_admin_can_delete_single_listing(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-DEL-1",
            "sku": "SKU-DEL-1",
            "title": "to delete",
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    listing_id = create_resp.json()["data"]["id"]

    delete_resp = client.delete(
        f"/api/v1/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 200

    get_resp = client.get(
        f"/api/v1/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 404


def test_listing_keeps_own_cost_after_spec_update(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-COST-LINK",
            "sku": "SKU-COST-LINK",
            "title": "cost link",
            "spec_id": 100,
            "unit_product_cost": "9.999",
            "unit_intl_fee": "0.888",
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    listing_id = create_resp.json()["data"]["id"]

    spec_update_resp = client.put(
        "/api/v1/specs/100",
        headers={"Authorization": f"Bearer {token}"},
        json={"unit_product_cost": "55.555", "unit_intl_fee": "6.666"},
    )
    assert spec_update_resp.status_code == 200

    listing_resp = client.get(
        f"/api/v1/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing_resp.status_code == 200
    assert listing_resp.json()["data"]["unit_product_cost"] == "9.999"
    assert listing_resp.json()["data"]["unit_intl_fee"] == "0.888"


def test_delete_referenced_spec_should_not_return_500(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-SPEC-DEL",
            "sku": "SKU-SPEC-DEL",
            "title": "spec delete relation",
            "spec_id": 100,
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200

    delete_spec_resp = client.delete(
        "/api/v1/specs/100",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_spec_resp.status_code == 200

    listing_resp = client.get(
        "/api/v1/listings/1000",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing_resp.status_code == 200
    assert listing_resp.json()["data"]["spec_id"] is None


def test_batch_delete_with_missing_id_returns_400_and_no_partial_delete(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/listings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "store_id": 1,
            "asin": "ASIN-BD-1",
            "sku": "SKU-BD-1",
            "title": "batch delete guard",
            "status": "ENABLED",
        },
    )
    assert create_resp.status_code == 200
    listing_id = create_resp.json()["data"]["id"]

    delete_resp = client.request(
        "DELETE",
        "/api/v1/listings/batch",
        headers={"Authorization": f"Bearer {token}"},
        json={"ids": [listing_id, 999999]},
    )
    assert delete_resp.status_code == 400
    assert delete_resp.json()["code"] == 40000

    get_resp = client.get(
        f"/api/v1/listings/{listing_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
