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
from app.models.spec import Spec
from app.models.spec import SpecRule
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
        db.add_all([admin_role, editor_role])
        db.flush()

        admin_user = SysUser(id=10, username="admin", password_hash=hash_password("admin123"), status="ENABLED")
        editor_user = SysUser(id=11, username="editor", password_hash=hash_password("editor123"), status="ENABLED")
        db.add_all([admin_user, editor_user])
        db.flush()

        db.add_all(
            [
                SysUserRole(id=101, user_id=admin_user.id, role_id=admin_role.id),
                SysUserRole(id=102, user_id=editor_user.id, role_id=editor_role.id),
            ]
        )

        db.add(
            Spec(
                id=100,
                spec_name_std="16x20",
                marketplace="US",
                priority=10,
                unit_product_cost=12.345,
                unit_intl_fee=1.111,
                is_active=1,
                remark="seed",
            )
        )
        db.flush()
        db.add(
            SpecRule(
                id=1000,
                spec_id=100,
                rule_type="EXACT",
                pattern_text="16x20",
                ignore_case=1,
                priority=10,
                is_active=1,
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


def test_admin_can_crud_spec(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/specs",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "spec_name_std": "24x36",
            "marketplace": "US",
            "priority": 20,
            "unit_product_cost": "22.9988",
            "unit_intl_fee": "2.3333",
            "is_active": 1,
            "remark": "new",
        },
    )
    assert create_resp.status_code == 200
    created = create_resp.json()["data"]
    spec_id = created["id"]
    assert created["unit_product_cost"] == "22.999"
    assert created["unit_intl_fee"] == "2.333"

    update_resp = client.put(
        f"/api/v1/specs/{spec_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"priority": 30, "remark": "updated"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["priority"] == 30

    patch_resp = client.patch(
        f"/api/v1/specs/{spec_id}/active",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": 0},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["data"]["is_active"] == 0

    delete_resp = client.delete(
        f"/api/v1/specs/{spec_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 200
    assert delete_resp.json()["data"]["deleted"] is True


def test_admin_can_crud_rule_and_reorder(client) -> None:
    token = _login(client, "admin", "admin123")

    create_resp = client.post(
        "/api/v1/specs/100/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rule_type": "prefix",
            "pattern_text": "16x",
            "ignore_case": 1,
            "priority": 40,
            "is_active": 1,
        },
    )
    assert create_resp.status_code == 200
    rule_id = create_resp.json()["data"]["id"]
    assert create_resp.json()["data"]["rule_type"] == "PREFIX"

    update_resp = client.put(
        f"/api/v1/spec-rules/{rule_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"rule_type": "regex", "pattern_text": r"^16x[0-9]+$"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["rule_type"] == "REGEX"

    list_resp = client.get(
        "/api/v1/specs/100/rules",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()["data"]) == 2

    reorder_resp = client.put(
        "/api/v1/specs/100/rules/reorder",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "items": [
                {"rule_id": 1000, "priority": 2},
                {"rule_id": rule_id, "priority": 1},
            ]
        },
    )
    assert reorder_resp.status_code == 200
    reordered = reorder_resp.json()["data"]
    assert reordered[0]["id"] == rule_id
    assert reordered[0]["priority"] == 1

    patch_resp = client.patch(
        f"/api/v1/spec-rules/{rule_id}/active",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": 0},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["data"]["is_active"] == 0

    delete_resp = client.delete(
        f"/api/v1/spec-rules/{rule_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 200


def test_non_admin_access_returns_403(client) -> None:
    token = _login(client, "editor", "editor123")

    response = client.get(
        "/api/v1/specs",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40300


def test_rule_validation_and_duplicate_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")

    bad_type_resp = client.post(
        "/api/v1/specs/100/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rule_type": "contains",
            "pattern_text": "16",
            "priority": 11,
            "is_active": 1,
            "ignore_case": 1,
        },
    )
    assert bad_type_resp.status_code == 400

    dup_resp = client.post(
        "/api/v1/specs/100/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rule_type": "EXACT",
            "pattern_text": "16x20",
            "priority": 10,
            "is_active": 1,
            "ignore_case": 1,
        },
    )
    assert dup_resp.status_code == 400
    assert dup_resp.json()["code"] == 40000


def test_reorder_requires_all_rules_from_same_spec(client) -> None:
    token = _login(client, "admin", "admin123")

    create_spec_resp = client.post(
        "/api/v1/specs",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "spec_name_std": "30x40",
            "marketplace": "US",
            "priority": 1,
            "is_active": 1,
        },
    )
    assert create_spec_resp.status_code == 200
    spec_id = create_spec_resp.json()["data"]["id"]

    create_rule_resp = client.post(
        f"/api/v1/specs/{spec_id}/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rule_type": "EXACT",
            "pattern_text": "30x40",
            "priority": 1,
            "is_active": 1,
            "ignore_case": 1,
        },
    )
    assert create_rule_resp.status_code == 200
    other_rule_id = create_rule_resp.json()["data"]["id"]

    response = client.put(
        "/api/v1/specs/100/rules/reorder",
        headers={"Authorization": f"Bearer {token}"},
        json={"items": [{"rule_id": other_rule_id, "priority": 1}]},
    )
    assert response.status_code == 404


def test_unauthorized_returns_401(client) -> None:
    response = client.get("/api/v1/specs")
    assert response.status_code == 401
    assert response.json()["code"] == 40100


def test_update_with_null_required_fields_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")

    spec_resp = client.put(
        "/api/v1/specs/100",
        headers={"Authorization": f"Bearer {token}"},
        json={"spec_name_std": None},
    )
    assert spec_resp.status_code == 400

    rule_resp = client.put(
        "/api/v1/spec-rules/1000",
        headers={"Authorization": f"Bearer {token}"},
        json={"pattern_text": None},
    )
    assert rule_resp.status_code == 400


def test_non_admin_write_endpoints_return_403(client) -> None:
    token = _login(client, "editor", "editor123")

    create_spec_resp = client.post(
        "/api/v1/specs",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "spec_name_std": "forbidden-spec",
            "marketplace": "US",
            "priority": 1,
            "is_active": 1,
        },
    )
    assert create_spec_resp.status_code == 403
    assert create_spec_resp.json()["code"] == 40300

    update_spec_resp = client.put(
        "/api/v1/specs/100",
        headers={"Authorization": f"Bearer {token}"},
        json={"priority": 9},
    )
    assert update_spec_resp.status_code == 403
    assert update_spec_resp.json()["code"] == 40300

    create_rule_resp = client.post(
        "/api/v1/specs/100/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rule_type": "EXACT",
            "pattern_text": "forbidden",
            "priority": 2,
            "is_active": 1,
            "ignore_case": 1,
        },
    )
    assert create_rule_resp.status_code == 403
    assert create_rule_resp.json()["code"] == 40300

    reorder_resp = client.put(
        "/api/v1/specs/100/rules/reorder",
        headers={"Authorization": f"Bearer {token}"},
        json={"items": [{"rule_id": 1000, "priority": 3}]},
    )
    assert reorder_resp.status_code == 403
    assert reorder_resp.json()["code"] == 40300


def test_delete_spec_cascades_rules(client) -> None:
    token = _login(client, "admin", "admin123")

    create_spec_resp = client.post(
        "/api/v1/specs",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "spec_name_std": "cascade-spec",
            "marketplace": "US",
            "priority": 5,
            "is_active": 1,
        },
    )
    assert create_spec_resp.status_code == 200
    spec_id = create_spec_resp.json()["data"]["id"]

    create_rule_resp = client.post(
        f"/api/v1/specs/{spec_id}/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rule_type": "EXACT",
            "pattern_text": "cascade-rule",
            "priority": 1,
            "is_active": 1,
            "ignore_case": 1,
        },
    )
    assert create_rule_resp.status_code == 200
    rule_id = create_rule_resp.json()["data"]["id"]

    delete_resp = client.delete(
        f"/api/v1/specs/{spec_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 200
    assert delete_resp.json()["data"]["deleted"] is True

    get_rule_resp = client.get(
        f"/api/v1/spec-rules/{rule_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_rule_resp.status_code == 404
    assert get_rule_resp.json()["code"] == 40400


def test_cost_precision_overflow_should_not_return_500(client) -> None:
    token = _login(client, "admin", "admin123")

    response = client.post(
        "/api/v1/specs",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "spec_name_std": "precision-overflow",
            "marketplace": "US",
            "priority": 1,
            "unit_product_cost": "1000000000000000.00",
            "unit_intl_fee": "1.000",
            "is_active": 1,
        },
    )
    assert response.status_code in {400, 422}
    if response.status_code == 400:
        assert response.json()["code"] == 40000
        assert "decimal out of range" in response.json()["message"]
