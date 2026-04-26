from collections.abc import Generator
from datetime import date
from pathlib import Path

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
from app.models.audit_log import AuditLog
from app.models.fact import FactProductMonth
from app.models.import_job import ImportBatch
from app.models.import_job import StgAmzStdRow
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password
from app.api import import_job as import_api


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

        db.add_all(
            [
                Store(id=1, store_code="S-1", store_name="Store 1", marketplace="US", status="ENABLED"),
                Store(id=2, store_code="S-2", store_name="Store 2", marketplace="UK", status="ENABLED"),
            ]
        )
        db.flush()

        db.add(StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"))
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


def _fixture_bytes(name: str) -> bytes:
    fixture_path = Path(__file__).resolve().parents[2] / "fixtures" / name
    return fixture_path.read_bytes()


def test_upload_source_xlsx_and_create_batch_success(client) -> None:
    token = _login(client, "admin", "admin123")
    file_content = _fixture_bytes("source.xlsx")

    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("source.xlsx", file_content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert upload_resp.status_code == 200
    file_id = upload_resp.json()["data"]["id"]
    assert upload_resp.json()["data"]["file_ext"] == "xlsx"

    create_batch_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "file_id": file_id,
            "store_id": 1,
            "report_type": "FINANCE",
            "period_month": "2026-03-01",
        },
    )
    assert create_batch_resp.status_code == 200
    assert create_batch_resp.json()["data"]["status"] == "FILE_SAVED"


def test_upload_invalid_file_type_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")

    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("bad.txt", b"invalid", "text/plain")},
    )
    assert upload_resp.status_code == 400
    assert upload_resp.json()["code"] == 40000


def test_list_and_detail_apply_store_permission_filter(client) -> None:
    admin_token = _login(client, "admin", "admin123")
    editor_token = _login(client, "editor", "editor123")

    file1_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("source.csv", _fixture_bytes("source.csv"), "text/csv")},
    )
    assert file1_resp.status_code == 200

    file2_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("source.xlsx", _fixture_bytes("source.xlsx"), "application/octet-stream")},
    )
    assert file2_resp.status_code == 200

    batch1_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "file_id": file1_resp.json()["data"]["id"],
            "store_id": 1,
            "report_type": "FINANCE",
            "period_month": "2026-03-01",
        },
    )
    assert batch1_resp.status_code == 200
    batch1_id = batch1_resp.json()["data"]["id"]

    batch2_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "file_id": file2_resp.json()["data"]["id"],
            "store_id": 2,
            "report_type": "FINANCE",
            "period_month": "2026-04-01",
        },
    )
    assert batch2_resp.status_code == 200
    batch2_id = batch2_resp.json()["data"]["id"]

    editor_list_resp = client.get(
        "/api/v1/imports/batches?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert editor_list_resp.status_code == 200
    rows = editor_list_resp.json()["data"]["list"]
    assert len(rows) == 1
    assert rows[0]["id"] == batch1_id

    forbidden_detail_resp = client.get(
        f"/api/v1/imports/batches/{batch2_id}",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert forbidden_detail_resp.status_code == 403
    assert forbidden_detail_resp.json()["code"] == 40300


def test_operator_cannot_access_import_endpoints(client) -> None:
    token = _login(client, "operator", "operator123")

    response = client.get(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40300


def test_upload_empty_file_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")

    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert upload_resp.status_code == 400
    assert upload_resp.json()["code"] == 40000


def test_create_batch_with_invalid_period_month_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")
    file_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("source.csv", _fixture_bytes("source.csv"), "text/csv")},
    )
    assert file_resp.status_code == 200
    file_id = file_resp.json()["data"]["id"]

    create_batch_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "file_id": file_id,
            "store_id": 1,
            "report_type": "FINANCE",
            "period_month": "2026-03-15",
        },
    )
    assert create_batch_resp.status_code == 400
    assert create_batch_resp.json()["code"] == 40000


def test_editor_cannot_create_batch_for_unauthorized_store_returns_403(client) -> None:
    token = _login(client, "editor", "editor123")
    file_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("source.csv", _fixture_bytes("source.csv"), "text/csv")},
    )
    assert file_resp.status_code == 200
    file_id = file_resp.json()["data"]["id"]

    create_batch_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "file_id": file_id,
            "store_id": 2,
            "report_type": "FINANCE",
            "period_month": "2026-03-01",
        },
    )
    assert create_batch_resp.status_code == 403
    assert create_batch_resp.json()["code"] == 40300


def test_upload_file_exceeds_size_limit_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")
    original_size = import_api.settings.max_import_file_size
    import_api.settings.max_import_file_size = 3
    try:
        upload_resp = client.post(
            "/api/v1/imports/files",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("large.csv", b"1234", "text/csv")},
        )
    finally:
        import_api.settings.max_import_file_size = original_size

    assert upload_resp.status_code == 400
    assert upload_resp.json()["code"] == 40000


def test_list_batches_with_invalid_status_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")
    response = client.get(
        "/api/v1/imports/batches?status=INVALID_STATUS",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_delete_batch_cleans_related_stg_and_fact_rows(client, db_session: Session) -> None:
    token = _login(client, "admin", "admin123")
    file_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("source.csv", _fixture_bytes("source.csv"), "text/csv")},
    )
    assert file_resp.status_code == 200
    file_id = file_resp.json()["data"]["id"]

    batch_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "file_id": file_id,
            "store_id": 1,
            "report_type": "FINANCE",
            "period_month": "2026-03-01",
        },
    )
    assert batch_resp.status_code == 200
    batch_id = batch_resp.json()["data"]["id"]

    db_session.add(
        StgAmzStdRow(
            batch_id=batch_id,
            raw_row_id=1,
            store_id=1,
            asin="ASIN-X",
            sku="SKU-X",
            parse_status="SUCCESS",
            match_status="UNMATCHED",
        )
    )
    db_session.add(
        FactProductMonth(
            batch_id=batch_id,
            store_id=1,
            period_month=date(2026, 3, 1),
            asin="ASIN-X",
            sku="SKU-X",
            gmv=0,
            payment=0,
            cost_platforms=0,
            sales_num=0,
            sales_net=0,
            sales_refund=0,
            fba_fee=0,
            amz_fee=0,
            marketing_fee=0,
            ad_fee=0,
            inventory=0,
            inventory_clearance=0,
            inventory_disposal=0,
            inventory_remove=0,
            unit_product_cost=0,
            unit_intl_fee=0,
            cost_qty=0,
            total_product_cost=0,
            total_intl_fee=0,
            total_cost=0,
            gross_profit=0,
            estimated_gross_profit=0,
            is_active=1,
            is_deleted=0,
        )
    )
    batch = db_session.get(ImportBatch, batch_id)
    assert batch is not None
    batch.status = "FAILED"
    db_session.commit()

    delete_resp = client.delete(
        f"/api/v1/imports/batches/{batch_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 200
    assert delete_resp.json()["data"]["deleted"] is True

    detail_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["data"]["status"] == "DELETED"

    stg_count = db_session.query(StgAmzStdRow).filter(StgAmzStdRow.batch_id == batch_id).count()
    fact_count = db_session.query(FactProductMonth).filter(FactProductMonth.batch_id == batch_id).count()
    batch = db_session.get(ImportBatch, batch_id)
    audit_count = (
        db_session.query(AuditLog)
        .filter(AuditLog.biz_type == "IMPORT_BATCH")
        .filter(AuditLog.biz_id == batch_id)
        .count()
    )
    assert stg_count == 0
    assert fact_count == 0
    assert batch is not None and batch.status == "DELETED"
    assert audit_count == 1

    list_default_resp = client.get(
        "/api/v1/imports/batches?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_default_resp.status_code == 200
    ids_default = {item["id"] for item in list_default_resp.json()["data"]["list"]}
    assert batch_id not in ids_default

    list_include_deleted_resp = client.get(
        "/api/v1/imports/batches?pageNo=1&pageSize=20&includeDeleted=true",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_include_deleted_resp.status_code == 200
    ids_include_deleted = {item["id"] for item in list_include_deleted_resp.json()["data"]["list"]}
    assert batch_id in ids_include_deleted



