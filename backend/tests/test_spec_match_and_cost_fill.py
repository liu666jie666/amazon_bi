from collections.abc import Generator
from datetime import datetime
from datetime import timedelta

from sqlalchemy import update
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
from app.models.listing import ProductListing
from app.models.spec import Spec
from app.models.spec import SpecRule
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password


def _build_match_csv_bytes() -> bytes:
    return (
        "models,title,sku,asin,gmv,payment,sales_num,sales_refund,inventory_clearance,inventory_disposal,inventory_remove\n"
        "MODEL-16x20,Alpha Product,SKU-L1,ASIN-L1,100,70,10,1,0,0,0\n"
        "N/A,Special 24x36 Poster,SKU-X,ASIN-A2,50,20,5,0,0,0,0\n"
        "N/A,Unknown Product,SKU-NO,ASIN-NO,60,18,4,0,0,0,0\n"
    ).encode("utf-8")


def _login(client, username: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


def _upload_and_create_batch(client, token: str, *, store_id: int) -> int:
    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("match.csv", _build_match_csv_bytes(), "text/csv")},
    )
    assert upload_resp.status_code == 200
    file_id = upload_resp.json()["data"]["id"]

    batch_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "file_id": file_id,
            "store_id": store_id,
            "report_type": "FINANCE",
            "period_month": "2026-03-01",
        },
    )
    assert batch_resp.status_code == 200
    return batch_resp.json()["data"]["id"]


def _parse_raw(client, token: str, batch_id: int) -> None:
    response = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "RAW_SAVED"


def _standardize(client, token: str, batch_id: int) -> None:
    response = client.post(
        f"/api/v1/imports/batches/{batch_id}/standardize",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "STANDARDIZED"


def _seed_data(db: Session) -> None:
    db.add_all(
        [
            SysRole(id=1, role_code="ADMIN", role_name="ADMIN"),
            SysRole(id=2, role_code="EDITOR", role_name="EDITOR"),
            SysRole(id=3, role_code="OPERATOR", role_name="OPERATOR"),
        ]
    )
    db.flush()

    db.add_all(
        [
            SysUser(id=10, username="admin", password_hash=hash_password("admin123"), status="ENABLED"),
            SysUser(id=11, username="editor", password_hash=hash_password("editor123"), status="ENABLED"),
        ]
    )
    db.flush()

    db.add_all(
        [
            SysUserRole(id=101, user_id=10, role_id=1),
            SysUserRole(id=102, user_id=11, role_id=2),
        ]
    )

    db.add_all(
        [
            Store(id=1, store_code="S-1", store_name="Store 1", marketplace="US", currency_code="USD", status="ENABLED"),
            Store(id=2, store_code="S-2", store_name="Store 2", marketplace="UK", currency_code="USD", status="ENABLED"),
        ]
    )
    db.flush()
    db.add(StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"))

    db.add_all(
        [
            Spec(id=100, spec_name_std="16x20", marketplace="US", priority=1, unit_product_cost=7.500, unit_intl_fee=0.700, is_active=1),
            Spec(id=101, spec_name_std="24x36", marketplace="US", priority=2, unit_product_cost=5.500, unit_intl_fee=0.500, is_active=1),
        ]
    )
    db.flush()
    db.add_all(
        [
            SpecRule(id=1000, spec_id=100, rule_type="EXACT", pattern_text="MODEL-16x20", ignore_case=1, priority=1, is_active=1),
            SpecRule(id=1001, spec_id=101, rule_type="PREFIX", pattern_text="Special 24x36", ignore_case=1, priority=2, is_active=1),
        ]
    )

    db.add_all(
        [
            ProductListing(
                id=10000,
                store_id=1,
                asin="ASIN-L1",
                sku="SKU-L1",
                title="Listing By SKU",
                spec_id=100,
                unit_product_cost=9.111,
                unit_intl_fee=1.222,
                match_status="MANUAL_CONFIRMED",
                status="ENABLED",
            ),
            ProductListing(
                id=10001,
                store_id=1,
                asin="ASIN-A2",
                sku="SKU-OTHER",
                title="Listing By ASIN",
                spec_id=101,
                unit_product_cost=None,
                unit_intl_fee=None,
                match_status="UNMATCHED",
                status="ENABLED",
            ),
            ProductListing(
                id=10002,
                store_id=1,
                asin="ASIN-DISABLED",
                sku="SKU-DISABLED",
                title="Disabled Listing",
                spec_id=100,
                unit_product_cost=1.111,
                unit_intl_fee=0.111,
                match_status="UNMATCHED",
                status="DISABLED",
            ),
        ]
    )
    db.commit()


def _build_client():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = testing_session_local()
    _seed_data(db)

    def override_get_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = override_get_db
    from fastapi.testclient import TestClient

    client = TestClient(app)
    return client, db


def test_match_and_cost_fill_priority_and_unmatched_query() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        match_resp = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert match_resp.status_code == 200
        assert match_resp.json()["data"]["status"] == "MATCHING"
        assert match_resp.json()["data"]["total_rows"] == 3
        assert match_resp.json()["data"]["matched_rows"] == 2
        assert match_resp.json()["data"]["unmatched_rows"] == 1

        stg_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert stg_resp.status_code == 200
        rows = stg_resp.json()["data"]["list"]
        by_sku = {item["sku"]: item for item in rows}

        row_sku = by_sku["SKU-L1"]
        assert row_sku["match_status"] == "AUTO_MATCHED"
        assert row_sku["listing_id"] is not None
        assert row_sku["spec_id"] == 100
        assert row_sku["asin_product"] == "9.111"
        assert row_sku["asin_intl_fee"] == "1.222"

        row_title = by_sku["SKU-X"]
        assert row_title["match_status"] == "AUTO_MATCHED"
        assert row_title["listing_id"] is not None
        assert row_title["spec_id"] == 101
        assert row_title["asin_product"] == "5.500"
        assert row_title["asin_intl_fee"] == "0.500"

        row_unmatched = by_sku["SKU-NO"]
        assert row_unmatched["match_status"] == "MATCH_FAILED"
        assert row_unmatched["spec_id"] is None

        failed_only_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20&matchStatus=MATCH_FAILED",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert failed_only_resp.status_code == 200
        assert failed_only_resp.json()["data"]["total"] == 1
        assert failed_only_resp.json()["data"]["list"][0]["sku"] == "SKU-NO"

        sku_filter_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20&sku=SKU-X",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert sku_filter_resp.status_code == 200
        assert sku_filter_resp.json()["data"]["total"] == 1
        assert sku_filter_resp.json()["data"]["list"][0]["sku"] == "SKU-X"

        unmatched_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/unmatched?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert unmatched_resp.status_code == 200
        assert unmatched_resp.json()["data"]["total"] == 1
        assert unmatched_resp.json()["data"]["list"][0]["sku"] == "SKU-NO"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_spec_cost_requires_standardized_status() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)

        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_editor_cannot_match_for_unauthorized_store() -> None:
    client, db = _build_client()
    try:
        admin_token = _login(client, "admin", "admin123")
        editor_token = _login(client, "editor", "editor123")
        batch_id = _upload_and_create_batch(client, admin_token, store_id=2)
        _parse_raw(client, admin_token, batch_id)
        _standardize(client, admin_token, batch_id)

        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {editor_token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_unmatched_list_forbidden_for_unauthorized_store() -> None:
    client, db = _build_client()
    try:
        admin_token = _login(client, "admin", "admin123")
        editor_token = _login(client, "editor", "editor123")
        batch_id = _upload_and_create_batch(client, admin_token, store_id=2)
        _parse_raw(client, admin_token, batch_id)
        _standardize(client, admin_token, batch_id)
        _ = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        response = client.get(
            f"/api/v1/imports/batches/{batch_id}/unmatched?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {editor_token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_spec_cost_second_call_without_restandardize_returns_200() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        first = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        second = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert first.status_code == 200
        assert second.status_code == 200
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_should_filter_spec_rules_by_store_marketplace() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        # store_id=2 is UK, but seeded specs/rules are US marketplace only.
        batch_id = _upload_and_create_batch(client, token, store_id=2)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["matched_rows"] == 0
        assert response.json()["data"]["unmatched_rows"] == 3
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_should_not_use_disabled_listing_for_cost_fill() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        upload_resp = client.post(
            "/api/v1/imports/files",
            headers={"Authorization": f"Bearer {token}"},
            files={
                "file": (
                    "disabled.csv",
                    (
                        "models,title,sku,asin,gmv,payment,sales_num,sales_refund,inventory_clearance,inventory_disposal,inventory_remove\n"
                        "N/A,Unknown Product,SKU-DISABLED,ASIN-DISABLED,60,18,4,0,0,0,0\n"
                    ).encode("utf-8"),
                    "text/csv",
                )
            },
        )
        assert upload_resp.status_code == 200
        file_id = upload_resp.json()["data"]["id"]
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
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        rows_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert rows_resp.status_code == 200
        row = rows_resp.json()["data"]["list"][0]
        assert row["listing_id"] is None
        assert row["parse_error"] is not None
        assert "cost fallback failed" in row["parse_error"]
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_marks_abnormal_when_cost_still_missing() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)
        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        batch_detail = client.get(
            f"/api/v1/imports/batches/{batch_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert batch_detail.status_code == 200
        assert batch_detail.json()["data"]["abnormal_amount_rows"] >= 1
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_when_batch_already_matching_allows_retry() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        db.execute(update(ImportBatch).where(ImportBatch.id == batch_id).values(status="MATCHING"))
        db.commit()

        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_match_when_batch_matching_timeout_should_recover() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        db.execute(
            update(ImportBatch)
            .where(ImportBatch.id == batch_id)
            .values(status="MATCHING", updated_at=datetime.utcnow() - timedelta(minutes=31))
        )
        db.commit()

        response = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_bulk_assign_spec_updates_spec_and_cost() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _upload_and_create_batch(client, token, store_id=1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        rows_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert rows_resp.status_code == 200
        row_ids = [item["id"] for item in rows_resp.json()["data"]["list"][:2]]

        assign_resp = client.post(
            f"/api/v1/imports/batches/{batch_id}/stg-rows/spec-bulk",
            headers={"Authorization": f"Bearer {token}"},
            json={"row_ids": row_ids, "spec_id": 101},
        )
        assert assign_resp.status_code == 200
        assert assign_resp.json()["data"]["updated_rows"] == 2

        after_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert after_resp.status_code == 200
        rows = [item for item in after_resp.json()["data"]["list"] if item["id"] in row_ids]
        assert len(rows) == 2
        for item in rows:
            assert item["spec_id"] == 101
            assert item["match_status"] == "MANUAL_MATCHED"
            assert item["asin_product"] == "5.500"
            assert item["asin_intl_fee"] == "0.500"
    finally:
        app.dependency_overrides.clear()
        db.close()
