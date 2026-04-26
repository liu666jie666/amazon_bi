from collections.abc import Generator
from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import get_db
from app.main import app
from app.models.auth import SysRole
from app.models.auth import SysUser
from app.models.auth import SysUserRole
from app.models.base import Base
from app.models.fact import FactProductMonth
from app.models.import_job import ImportBatch
from app.models.import_job import ImportFile
from app.models.import_job import StgAmzStdRow
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password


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
            SysUser(id=12, username="operator", password_hash=hash_password("operator123"), status="ENABLED"),
        ]
    )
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
            Store(id=1, store_code="S-1", store_name="Store 1", marketplace="US", currency_code="USD", status="ENABLED"),
            Store(id=2, store_code="S-2", store_name="Store 2", marketplace="UK", currency_code="GBP", status="ENABLED"),
        ]
    )
    db.flush()
    db.add(StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"))

    file_item = ImportFile(
        id=100,
        file_name="fpm.csv",
        file_ext="csv",
        file_size=10,
        file_hash="hash",
        mime_type="text/csv",
        storage_type="DB",
        storage_path=None,
        file_binary=b"seed",
        uploaded_by=10,
    )
    db.add(file_item)
    db.flush()

    db.add_all(
        [
            ImportBatch(
                id=1000,
                file_id=100,
                store_id=1,
                report_type="FINANCE",
                period_month=date(2026, 3, 1),
                status="MATCHING",
                uploaded_by=10,
            ),
            ImportBatch(
                id=2000,
                file_id=100,
                store_id=2,
                report_type="FINANCE",
                period_month=date(2026, 3, 1),
                status="MATCHING",
                uploaded_by=10,
            ),
        ]
    )
    db.flush()

    db.add_all(
        [
            StgAmzStdRow(
                id=1,
                batch_id=1000,
                raw_row_id=1,
                store_id=1,
                listing_id=101,
                spec_id=201,
                asin="ASIN-A",
                sku="SKU-A",
                title="Title A",
                gmv=Decimal("100.000"),
                payment=Decimal("70.000"),
                cost_platforms=Decimal("30.000"),
                sales_num=Decimal("10.000"),
                sales_net=Decimal("9.000"),
                sales_refund=Decimal("2.000"),
                fba_fee=Decimal("5.000"),
                amz_fee=Decimal("3.000"),
                marketing_fee=Decimal("5.000"),
                ad_fee=Decimal("1.000"),
                inventory=Decimal("20.000"),
                inventory_clearance=Decimal("1.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("1.000"),
                aged_inv_surcharge_total=Decimal("1.100"),
                aged_inv_charged_qty=Decimal("2.200"),
                storage_util_surcharge_total=Decimal("3.300"),
                storage_util_charged_qty=Decimal("4.400"),
                sponsored_prod_charged_qty=Decimal("5.500"),
                asin_product=Decimal("2.000"),
                asin_intl_fee=Decimal("1.000"),
                parse_status="SUCCESS",
                match_status="AUTO_MATCHED",
            ),
            StgAmzStdRow(
                id=2,
                batch_id=1000,
                raw_row_id=2,
                store_id=1,
                listing_id=101,
                spec_id=201,
                asin="ASIN-A",
                sku="SKU-A",
                title="Title A",
                gmv=Decimal("50.000"),
                payment=Decimal("35.000"),
                cost_platforms=Decimal("15.000"),
                sales_num=Decimal("5.000"),
                sales_net=Decimal("5.000"),
                sales_refund=Decimal("1.000"),
                fba_fee=Decimal("2.000"),
                amz_fee=Decimal("1.000"),
                marketing_fee=Decimal("2.000"),
                ad_fee=Decimal("1.000"),
                inventory=Decimal("10.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("1.000"),
                inventory_remove=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("0.900"),
                aged_inv_charged_qty=Decimal("1.800"),
                storage_util_surcharge_total=Decimal("2.700"),
                storage_util_charged_qty=Decimal("3.600"),
                sponsored_prod_charged_qty=Decimal("4.500"),
                asin_product=Decimal("2.000"),
                asin_intl_fee=Decimal("1.000"),
                parse_status="SUCCESS",
                match_status="AUTO_MATCHED",
            ),
            StgAmzStdRow(
                id=3,
                batch_id=1000,
                raw_row_id=3,
                store_id=1,
                listing_id=102,
                spec_id=202,
                asin="ASIN-ZERO",
                sku="SKU-ZERO",
                title="Zero Case",
                gmv=Decimal("0.000"),
                payment=Decimal("0.000"),
                cost_platforms=Decimal("0.000"),
                sales_num=Decimal("0.000"),
                sales_net=Decimal("0.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                marketing_fee=Decimal("1.000"),
                ad_fee=Decimal("0.000"),
                inventory=Decimal("0.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("0.000"),
                aged_inv_charged_qty=Decimal("0.000"),
                storage_util_surcharge_total=Decimal("0.000"),
                storage_util_charged_qty=Decimal("0.000"),
                sponsored_prod_charged_qty=Decimal("0.000"),
                asin_product=Decimal("1.000"),
                asin_intl_fee=Decimal("1.000"),
                parse_status="SUCCESS",
                match_status="AUTO_MATCHED",
            ),
            StgAmzStdRow(
                id=4,
                batch_id=2000,
                raw_row_id=4,
                store_id=2,
                asin="ASIN-B",
                sku="SKU-B",
                gmv=Decimal("10.000"),
                payment=Decimal("8.000"),
                cost_platforms=Decimal("2.000"),
                sales_num=Decimal("1.000"),
                inventory=Decimal("1.000"),
                aged_inv_surcharge_total=Decimal("0.100"),
                aged_inv_charged_qty=Decimal("0.200"),
                storage_util_surcharge_total=Decimal("0.300"),
                storage_util_charged_qty=Decimal("0.400"),
                sponsored_prod_charged_qty=Decimal("0.500"),
                asin_product=Decimal("1.000"),
                asin_intl_fee=Decimal("1.000"),
                parse_status="SUCCESS",
                match_status="AUTO_MATCHED",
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


def test_calculate_fact_product_month_success_and_formula() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-product",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "SUCCESS"
        assert response.json()["data"]["fact_rows"] == 2

        listed = client.get(
            "/api/v1/imports/batches/1000/fact-product-month?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed.status_code == 200
        assert listed.json()["data"]["total"] == 2

        rows = listed.json()["data"]["list"]
        by_sku = {item["sku"]: item for item in rows}
        row_a = by_sku["SKU-A"]
        assert row_a["batch_id"] == 1000
        assert row_a["gmv"] == "150.000"
        assert row_a["payment"] == "105.000"
        assert row_a["cost_qty"] == "18.000"
        assert row_a["total_product_cost"] == "36.000"
        assert row_a["total_intl_fee"] == "18.000"
        assert row_a["total_cost"] == "99.000"
        assert row_a["gross_profit"] == "51.000"
        assert row_a["estimated_gross_profit"] == "51.000"
        assert row_a["payment_rate"] == "0.700000"
        assert row_a["profit_rate"] == "0.340000"
        assert row_a["refund_rate"] == "0.200000"
        assert row_a["marketing_rate"] == "0.046667"
        assert row_a["avg_order_price"] == "10.000"
        assert row_a["inventory_gmv_ratio"] == "5.000000"
        assert row_a["turnover_months"] == "2.000000"
        assert row_a["disposal_inventory_rate"] == "0.033333"
        assert row_a["aged_inv_surcharge_total"] == "2.000"
        assert row_a["aged_inv_charged_qty"] == "4.000"
        assert row_a["storage_util_surcharge_total"] == "6.000"
        assert row_a["storage_util_charged_qty"] == "8.000"
        assert row_a["sponsored_prod_charged_qty"] == "10.000"

        row_zero = by_sku["SKU-ZERO"]
        assert row_zero["payment_rate"] is None
        assert row_zero["profit_rate"] is None
        assert row_zero["refund_rate"] is None
        assert row_zero["marketing_rate"] is None
        assert row_zero["avg_order_price"] is None
        assert row_zero["inventory_gmv_ratio"] is None
        assert row_zero["turnover_months"] is None
        assert row_zero["disposal_inventory_rate"] is None

        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 1000))
        assert batch is not None
        assert batch.status == "SUCCESS"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_product_month_recalculate_is_idempotent() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        first = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-product",
            headers={"Authorization": f"Bearer {token}"},
        )
        second = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-product",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert first.status_code == 200
        assert second.status_code == 200
        total_rows = int(
            db.scalar(select(func.count(FactProductMonth.id)).where(FactProductMonth.batch_id == 1000)) or 0
        )
        assert total_rows == 2
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_product_month_forbidden_for_unauthorized_editor() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "editor", "editor123")
        response = client.post(
            "/api/v1/imports/batches/2000/calculate-fact-product",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_product_month_requires_login() -> None:
    client, db = _build_client()
    try:
        response = client.post("/api/v1/imports/batches/1000/calculate-fact-product")
        assert response.status_code == 401
        assert response.json()["code"] == 40100
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_fact_cost_platforms_uses_formula_gmv_minus_payment() -> None:
    client, db = _build_client()
    try:
        row = db.scalar(select(StgAmzStdRow).where(StgAmzStdRow.id == 1))
        assert row is not None
        row.cost_platforms = Decimal("999.000")
        db.commit()

        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-product",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        listed = client.get(
            "/api/v1/imports/batches/1000/fact-product-month?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed.status_code == 200
        rows = listed.json()["data"]["list"]
        row_a = next(item for item in rows if item["sku"] == "SKU-A")
        assert row_a["cost_platforms"] == "45.000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_product_rejects_when_batch_is_calculating() -> None:
    client, db = _build_client()
    try:
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 1000))
        assert batch is not None
        batch.status = "CALCULATING"
        db.commit()

        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-product",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()
