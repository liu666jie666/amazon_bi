from collections.abc import Generator
from datetime import datetime
from datetime import timedelta

from sqlalchemy import create_engine
from sqlalchemy import update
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
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password


def _build_standard_csv_bytes() -> bytes:
    return (
        "product,product,finance,finance,finance,sales,finance,cost,cost\n"
        "asin,sku,gmv,payment,payment_rate,sales_num,refund_rate,asin_product,asin_intl_fee\n"
        "B0ABC12345,SKU-1,\"1.234,567\",(12.345),\"12,5%\",10,2.5%,\"1,200\",\"3,400\"\n"
        "B0XYZ67890,SKU-2,200.1,100,0.45,2,150%,1.5,2.5\n"
        ",,12,3,4%,1,1%,0.1,0.2\n"
    ).encode("utf-8")


def _build_simple_csv_bytes() -> bytes:
    return (
        "product,product,finance\n"
        "asin,sku,gmv\n"
        "B0ABC12345,SKU-1,100\n"
    ).encode("utf-8")


def _build_fixed_index_csv_bytes() -> bytes:
    width = 380
    row1 = [f"H{i}" for i in range(1, width + 1)]
    row2 = [f"h{i}" for i in range(1, width + 1)]
    row2[0] = "asin"
    row2[1] = "sku"
    row2[2] = "gmv"
    row2[3] = "payment"
    row2[5] = "sales_num"

    detail = [""] * width
    detail[0] = "B0FIXED1234"
    detail[1] = "SKU-FIXED"
    detail[2] = "100"
    detail[3] = "70"
    detail[5] = "5"
    detail[233] = "234.123"  # index 234 (inventory)
    detail[239] = "240.123"  # index 240
    detail[241] = "242.123"  # index 242
    detail[247] = "248.123"  # index 248
    detail[249] = "250.123"  # index 250
    detail[373] = "374.123"  # index 374
    return (
        ",".join(row1)
        + "\n"
        + ",".join(row2)
        + "\n"
        + ",".join(detail)
        + "\n"
    ).encode("utf-8")


def _login(client, username: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


def _create_batch(client, token: str, file_name: str, content: bytes, store_id: int = 1) -> int:
    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (file_name, content, "text/csv")},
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


def _standardize(client, token: str, batch_id: int):
    return client.post(
        f"/api/v1/imports/batches/{batch_id}/standardize",
        headers={"Authorization": f"Bearer {token}"},
    )


def _list_stg(client, token: str, batch_id: int):
    return client.get(
        f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=200",
        headers={"Authorization": f"Bearer {token}"},
    )


def _seed_data(db: Session) -> None:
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


def test_standardize_success_and_parse_error_isolation() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "std.csv", _build_standard_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)

        response = _standardize(client, token, batch_id)
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "STANDARDIZED"
        assert response.json()["data"]["success_rows"] >= 2
        assert response.json()["data"]["failed_rows"] >= 1

        list_resp = _list_stg(client, token, batch_id)
        assert list_resp.status_code == 200
        rows = list_resp.json()["data"]["list"]
        assert len(rows) >= 3
        assert any(item["parse_status"] == "FAILED" for item in rows)
        success_rows = [item for item in rows if item["parse_status"] == "SUCCESS"]
        assert len(success_rows) >= 2

        sample = success_rows[0]
        assert sample["raw_row_id"] is not None
        assert "spec_name" in sample
        assert sample["payment_rate"] is None or (0 <= float(sample["payment_rate"]) <= 1)
        assert sample["refund_rate"] is None or (0 <= float(sample["refund_rate"]) <= 1)

        sample_map = {item["sku"]: item for item in success_rows if item.get("sku")}
        assert "SKU-1" in sample_map
        row1 = sample_map["SKU-1"]
        assert row1["gmv"] == "1234.567"
        assert row1["payment"] == "-12.345"
        assert row1["payment_rate"] == "0.125000"
        assert row1["asin_product"] == "1200.000"
        assert row1["asin_intl_fee"] == "3400.000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_standardize_editor_forbidden_for_unauthorized_store() -> None:
    client, db = _build_client()
    try:
        admin_token = _login(client, "admin", "admin123")
        editor_token = _login(client, "editor", "editor123")
        batch_id = _create_batch(client, admin_token, "simple.csv", _build_simple_csv_bytes(), 2)
        _parse_raw(client, admin_token, batch_id)

        response = _standardize(client, editor_token, batch_id)
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_list_stg_rows_parse_status_filter_success() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "std.csv", _build_standard_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)
        std_resp = _standardize(client, token, batch_id)
        assert std_resp.status_code == 200

        success_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=200&parseStatus=SUCCESS",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert success_resp.status_code == 200
        success_rows = success_resp.json()["data"]["list"]
        assert len(success_rows) >= 1
        assert all(item["parse_status"] == "SUCCESS" for item in success_rows)

        failed_resp = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=200&parseStatus=FAILED",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert failed_resp.status_code == 200
        failed_rows = failed_resp.json()["data"]["list"]
        assert len(failed_rows) >= 1
        assert all(item["parse_status"] == "FAILED" for item in failed_rows)
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_list_stg_rows_invalid_parse_status_returns_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "simple.csv", _build_simple_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        response = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=20&parseStatus=BAD",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_standardize_when_batch_is_standardizing_returns_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "simple.csv", _build_simple_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)

        db.execute(
            update(ImportBatch)
            .where(ImportBatch.id == batch_id)
            .values(status="STANDARDIZING")
        )
        db.commit()

        response = _standardize(client, token, batch_id)
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_standardize_rebuilds_stg_rows_idempotent_count() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "std.csv", _build_standard_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)

        first_resp = _standardize(client, token, batch_id)
        assert first_resp.status_code == 200
        first_rows_resp = _list_stg(client, token, batch_id)
        assert first_rows_resp.status_code == 200
        first_total = first_rows_resp.json()["data"]["total"]

        second_resp = _standardize(client, token, batch_id)
        assert second_resp.status_code == 200
        second_rows_resp = _list_stg(client, token, batch_id)
        assert second_rows_resp.status_code == 200
        second_total = second_rows_resp.json()["data"]["total"]

        assert second_total == first_total
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_standardize_can_recover_from_stale_standardizing_lock() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "simple.csv", _build_simple_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)

        stale_at = datetime.utcnow() - timedelta(hours=2)
        db.execute(
            update(ImportBatch)
            .where(ImportBatch.id == batch_id)
            .values(status="STANDARDIZING", updated_at=stale_at)
        )
        db.commit()

        response = _standardize(client, token, batch_id)
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "STANDARDIZED"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_list_stg_rows_support_asin_filter() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "std.csv", _build_standard_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        response = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=50&asin=B0ABC",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        rows = response.json()["data"]["list"]
        assert len(rows) >= 1
        assert all((item.get("asin") or "").find("B0ABC") >= 0 for item in rows)
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_list_stg_rows_support_sorting() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "std.csv", _build_standard_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)
        _standardize(client, token, batch_id)

        response = client.get(
            f"/api/v1/imports/batches/{batch_id}/stg-rows?pageNo=1&pageSize=50&sortBy=asin&sortOrder=desc",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        rows = response.json()["data"]["list"]
        asin_values = [item.get("asin") for item in rows if item.get("asin")]
        assert asin_values == sorted(asin_values, reverse=True)
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_standardize_reads_new_fixed_index_fields() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        batch_id = _create_batch(client, token, "fixed.csv", _build_fixed_index_csv_bytes(), 1)
        _parse_raw(client, token, batch_id)
        std_resp = _standardize(client, token, batch_id)
        assert std_resp.status_code == 200

        list_resp = _list_stg(client, token, batch_id)
        assert list_resp.status_code == 200
        rows = [item for item in list_resp.json()["data"]["list"] if item.get("sku") == "SKU-FIXED"]
        assert len(rows) == 1
        row = rows[0]
        assert row["inventory"] == "234.123"
        assert row["storage_util_surcharge_total"] == "240.123"
        assert row["storage_util_charged_qty"] == "242.123"
        assert row["aged_inv_surcharge_total"] == "248.123"
        assert row["aged_inv_charged_qty"] == "250.123"
        assert row["sponsored_prod_charged_qty"] == "374.123"
    finally:
        app.dependency_overrides.clear()
        db.close()
