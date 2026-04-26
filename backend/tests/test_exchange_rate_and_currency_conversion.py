from collections.abc import Generator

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
from app.models.spec import SpecRule
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password


def _build_csv() -> bytes:
    return (
        "models,title,sku,asin,gmv,payment,marketing_fee,sales_num,sales_refund,inventory_clearance,inventory_disposal,inventory_remove\n"
        "MODEL-16x20,Alpha Product,SKU-L1,ASIN-L1,100,70,5,10,0,0,0,0\n"
    ).encode("utf-8")


def _login(client, username: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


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
            Store(id=1, store_code="S-EUR", store_name="Store EUR", marketplace="US", currency_code="EUR", status="ENABLED"),
            Store(id=2, store_code="S-USD", store_name="Store USD", marketplace="US", currency_code="USD", status="ENABLED"),
        ]
    )
    db.flush()
    db.add(StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"))

    db.add(Spec(id=100, spec_name_std="16x20", marketplace="US", priority=1, unit_product_cost=3.333, unit_intl_fee=1.111, is_active=1))
    db.flush()
    db.add(SpecRule(id=1000, spec_id=100, rule_type="EXACT", pattern_text="MODEL-16x20", ignore_case=1, priority=1, is_active=1))
    db.add(
        ProductListing(
            id=10000,
            store_id=1,
            asin="ASIN-L1",
            sku="SKU-L1",
            title="Listing By SKU",
            spec_id=100,
            unit_product_cost=2.000,
            unit_intl_fee=1.000,
            match_status="MANUAL_CONFIRMED",
            status="ENABLED",
        )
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


def _create_batch(client, token: str, store_id: int) -> int:
    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("fx.csv", _build_csv(), "text/csv")},
    )
    assert upload_resp.status_code == 200
    file_id = upload_resp.json()["data"]["id"]
    batch_resp = client.post(
        "/api/v1/imports/batches",
        headers={"Authorization": f"Bearer {token}"},
        json={"file_id": file_id, "store_id": store_id, "report_type": "FINANCE", "period_month": "2026-03-01"},
    )
    assert batch_resp.status_code == 200
    return batch_resp.json()["data"]["id"]


def _parse_and_standardize(client, token: str, batch_id: int) -> None:
    p = client.post(f"/api/v1/imports/batches/{batch_id}/parse-raw", headers={"Authorization": f"Bearer {token}"})
    assert p.status_code == 200
    s = client.post(f"/api/v1/imports/batches/{batch_id}/standardize", headers={"Authorization": f"Bearer {token}"})
    assert s.status_code == 200


def test_exchange_rate_crud_and_duplicate_validation() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        created = client.post(
            "/api/v1/exchange-rates",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "period_month": "2026-03-01",
                "source_currency": "EUR",
                "target_currency": "USD",
                "rate_value": "1.200000",
                "status": "ENABLED",
            },
        )
        assert created.status_code == 200
        rid = created.json()["data"]["id"]

        dup = client.post(
            "/api/v1/exchange-rates",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "period_month": "2026-03-01",
                "source_currency": "EUR",
                "target_currency": "USD",
                "rate_value": "1.250000",
                "status": "ENABLED",
            },
        )
        assert dup.status_code == 400

        listed = client.get(
            "/api/v1/exchange-rates?periodMonth=2026-03-01&sourceCurrency=EUR",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed.status_code == 200
        assert len(listed.json()["data"]) == 1

        updated = client.put(
            f"/api/v1/exchange-rates/{rid}",
            headers={"Authorization": f"Bearer {token}"},
            json={"rate_value": "1.230000"},
        )
        assert updated.status_code == 200
        assert updated.json()["data"]["rate_value"] == "1.230000"

        deleted = client.delete(
            f"/api/v1/exchange-rates/{rid}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert deleted.status_code == 200
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_exchange_rate_permission_checks() -> None:
    client, db = _build_client()
    try:
        editor = _login(client, "editor", "editor123")
        denied = client.get("/api/v1/exchange-rates", headers={"Authorization": f"Bearer {editor}"})
        assert denied.status_code == 403

        unauth = client.get("/api/v1/exchange-rates")
        assert unauth.status_code == 401
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_non_usd_conversion_and_output_contract() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        create_rate = client.post(
            "/api/v1/exchange-rates",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "period_month": "2026-03-01",
                "source_currency": "EUR",
                "target_currency": "USD",
                "rate_value": "1.200000",
                "status": "ENABLED",
            },
        )
        assert create_rate.status_code == 200

        batch_id = _create_batch(client, token, store_id=1)
        _parse_and_standardize(client, token, batch_id)
        match_resp = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert match_resp.status_code == 200

        rows = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert rows.status_code == 200
        row = rows.json()["data"]["list"][0]
        assert row["currency_code"] == "EUR"
        assert row["fx_rate_to_usd"] == "1.200000"
        assert row["gmv"] == "100.000"
        assert row["payment"] == "70.000"
        assert row["marketing_fee"] == "5.000"
        assert row["gmv_usd"] == "120.000"
        assert row["payment_usd"] == "84.000"
        assert row["marketing_fee_usd"] == "6.000"
        assert row["cost_platforms_usd"] == "36.000"
        assert row["total_cost_usd"] == "66.000"
        assert row["gross_profit_usd"] == "54.000"
        assert row["estimated_gross_profit_usd"] == "54.000"
        assert row["original_currency"] == "EUR"
        assert row["cost_currency"] == "USD"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_usd_currency_uses_rate_1_without_fx_record() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, store_id=2)
        _parse_and_standardize(client, token, batch_id)
        match_resp = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert match_resp.status_code == 200
        rows = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert rows.status_code == 200
        row = rows.json()["data"]["list"][0]
        assert row["currency_code"] == "USD"
        assert row["fx_rate_to_usd"] == "1.000000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_missing_fx_rate_returns_explicit_error_and_batch_kept_standardized() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, store_id=1)
        _parse_and_standardize(client, token, batch_id)
        match_resp = client.post(
            f"/api/v1/imports/batches/{batch_id}/match-spec-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert match_resp.status_code == 400
        assert "exchange rate not found" in match_resp.json()["message"]

        detail = client.get(
            f"/api/v1/imports/batches/{batch_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert detail.status_code == 200
        assert detail.json()["data"]["status"] == "STANDARDIZED"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_exchange_rate_create_invalid_target_currency_returns_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/exchange-rates",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "period_month": "2026-03-01",
                "source_currency": "EUR",
                "target_currency": "CNY",
                "rate_value": "1.200000",
                "status": "ENABLED",
            },
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_exchange_rate_create_invalid_period_month_returns_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/exchange-rates",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "period_month": "2026-03-15",
                "source_currency": "EUR",
                "target_currency": "USD",
                "rate_value": "1.200000",
                "status": "ENABLED",
            },
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_exchange_rate_update_invalid_period_month_returns_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        created = client.post(
            "/api/v1/exchange-rates",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "period_month": "2026-03-01",
                "source_currency": "EUR",
                "target_currency": "USD",
                "rate_value": "1.200000",
                "status": "ENABLED",
            },
        )
        assert created.status_code == 200
        rid = created.json()["data"]["id"]

        updated = client.put(
            f"/api/v1/exchange-rates/{rid}",
            headers={"Authorization": f"Bearer {token}"},
            json={"period_month": "2026-03-15"},
        )
        assert updated.status_code == 400
        assert updated.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()
