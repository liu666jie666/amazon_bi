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
from app.models.fact import FactStoreMonth
from app.models.import_job import ImportBatch
from app.models.import_job import ImportFile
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
            Store(id=2, store_code="S-2", store_name="Store 2", marketplace="UK", currency_code="GBP", status="ENABLED"),
        ]
    )
    db.flush()
    db.add(StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"))

    file_item = ImportFile(
        id=100,
        file_name="fsm.csv",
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
                status="SUCCESS",
                uploaded_by=10,
            ),
            ImportBatch(
                id=2000,
                file_id=100,
                store_id=2,
                report_type="FINANCE",
                period_month=date(2026, 3, 1),
                status="SUCCESS",
                uploaded_by=10,
            ),
            ImportBatch(
                id=3000,
                file_id=100,
                store_id=1,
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
            FactProductMonth(
                id=1,
                batch_id=1000,
                store_id=1,
                period_month=date(2026, 3, 1),
                asin="ASIN-A",
                sku="SKU-A",
                gmv=Decimal("150.000"),
                payment=Decimal("105.000"),
                cost_platforms=Decimal("45.000"),
                sales_num=Decimal("15.000"),
                sales_refund=Decimal("3.000"),
                marketing_fee=Decimal("7.000"),
                inventory=Decimal("30.000"),
                inventory_disposal=Decimal("1.000"),
                aged_inv_surcharge_total=Decimal("2.000"),
                aged_inv_charged_qty=Decimal("4.000"),
                storage_util_surcharge_total=Decimal("6.000"),
                storage_util_charged_qty=Decimal("8.000"),
                sponsored_prod_charged_qty=Decimal("10.000"),
                total_product_cost=Decimal("36.000"),
                total_intl_fee=Decimal("18.000"),
                total_cost=Decimal("99.000"),
                gross_profit=Decimal("51.000"),
                estimated_gross_profit=Decimal("51.000"),
                sales_net=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("0.000"),
                unit_intl_fee=Decimal("0.000"),
                cost_qty=Decimal("0.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactProductMonth(
                id=2,
                batch_id=1000,
                store_id=1,
                period_month=date(2026, 3, 1),
                asin="ASIN-Z",
                sku="SKU-Z",
                gmv=Decimal("0.000"),
                payment=Decimal("0.000"),
                cost_platforms=Decimal("0.000"),
                sales_num=Decimal("0.000"),
                sales_refund=Decimal("0.000"),
                marketing_fee=Decimal("1.000"),
                inventory=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("0.000"),
                aged_inv_charged_qty=Decimal("0.000"),
                storage_util_surcharge_total=Decimal("0.000"),
                storage_util_charged_qty=Decimal("0.000"),
                sponsored_prod_charged_qty=Decimal("0.000"),
                total_product_cost=Decimal("0.000"),
                total_intl_fee=Decimal("0.000"),
                total_cost=Decimal("0.000"),
                gross_profit=Decimal("0.000"),
                estimated_gross_profit=Decimal("0.000"),
                sales_net=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("0.000"),
                unit_intl_fee=Decimal("0.000"),
                cost_qty=Decimal("0.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactProductMonth(
                id=3,
                batch_id=2000,
                store_id=2,
                period_month=date(2026, 3, 1),
                asin="ASIN-B",
                sku="SKU-B",
                gmv=Decimal("10.000"),
                payment=Decimal("8.000"),
                cost_platforms=Decimal("2.000"),
                sales_num=Decimal("1.000"),
                sales_refund=Decimal("0.000"),
                marketing_fee=Decimal("1.000"),
                inventory=Decimal("1.000"),
                inventory_disposal=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("0.100"),
                aged_inv_charged_qty=Decimal("0.200"),
                storage_util_surcharge_total=Decimal("0.300"),
                storage_util_charged_qty=Decimal("0.400"),
                sponsored_prod_charged_qty=Decimal("0.500"),
                total_product_cost=Decimal("2.000"),
                total_intl_fee=Decimal("1.000"),
                total_cost=Decimal("5.000"),
                gross_profit=Decimal("5.000"),
                estimated_gross_profit=Decimal("5.000"),
                sales_net=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("0.000"),
                unit_intl_fee=Decimal("0.000"),
                cost_qty=Decimal("0.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactProductMonth(
                id=4,
                batch_id=3000,
                store_id=1,
                period_month=date(2026, 3, 1),
                asin="ASIN-C",
                sku="SKU-C",
                gmv=Decimal("10.000"),
                payment=Decimal("8.000"),
                cost_platforms=Decimal("2.000"),
                sales_num=Decimal("1.000"),
                sales_refund=Decimal("0.000"),
                marketing_fee=Decimal("0.000"),
                inventory=Decimal("1.000"),
                inventory_disposal=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("0.000"),
                aged_inv_charged_qty=Decimal("0.000"),
                storage_util_surcharge_total=Decimal("0.000"),
                storage_util_charged_qty=Decimal("0.000"),
                sponsored_prod_charged_qty=Decimal("0.000"),
                total_product_cost=Decimal("2.000"),
                total_intl_fee=Decimal("1.000"),
                total_cost=Decimal("5.000"),
                gross_profit=Decimal("5.000"),
                estimated_gross_profit=Decimal("5.000"),
                sales_net=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("0.000"),
                unit_intl_fee=Decimal("0.000"),
                cost_qty=Decimal("0.000"),
                is_active=1,
                is_deleted=0,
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


def test_calculate_fact_store_month_success_and_formula() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-store",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "SUCCESS"
        assert response.json()["data"]["fact_rows"] == 1

        listed = client.get(
            "/api/v1/imports/batches/1000/fact-store-month?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed.status_code == 200
        assert listed.json()["data"]["total"] == 1
        row = listed.json()["data"]["list"][0]

        assert row["gmv"] == "150.000"
        assert row["payment"] == "105.000"
        assert row["cost_platforms"] == "45.000"
        assert row["sales_num"] == "15.000"
        assert row["inventory"] == "30.000"
        assert row["inventory_disposal"] == "1.000"
        assert row["aged_inv_surcharge_total"] == "2.000"
        assert row["aged_inv_charged_qty"] == "4.000"
        assert row["storage_util_surcharge_total"] == "6.000"
        assert row["storage_util_charged_qty"] == "8.000"
        assert row["sponsored_prod_charged_qty"] == "10.000"
        assert row["total_product_cost"] == "36.000"
        assert row["total_intl_fee"] == "18.000"
        assert row["total_cost"] == "99.000"
        assert row["gross_profit"] == "51.000"
        assert row["estimated_gross_profit"] == "51.000"
        assert row["payment_rate"] == "0.700000"
        assert row["profit_rate"] == "0.340000"
        assert row["refund_rate"] == "0.200000"
        assert row["marketing_rate"] == "0.053333"
        assert row["avg_order_price"] == "10.000"
        assert row["inventory_gmv_ratio"] == "5.000000"
        assert row["turnover_months"] == "2.000000"
        assert row["disposal_inventory_rate"] == "0.033333"

        total_rows = int(
            db.scalar(select(func.count(FactStoreMonth.id)).where(FactStoreMonth.batch_id == 1000)) or 0
        )
        assert total_rows == 1
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_store_month_supports_scoped_recalculate() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        first = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-store",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert first.status_code == 200

        row = db.scalar(select(FactProductMonth).where(FactProductMonth.id == 1))
        assert row is not None
        row.gmv = Decimal("200.000")
        row.payment = Decimal("140.000")
        row.cost_platforms = Decimal("60.000")
        db.commit()

        second = client.post(
            "/api/v1/imports/batches/1000/calculate-fact-store?storeId=1&periodMonth=2026-03-01",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert second.status_code == 200
        assert second.json()["data"]["fact_rows"] == 1

        listed = client.get(
            "/api/v1/imports/batches/1000/fact-store-month?pageNo=1&pageSize=20&storeId=1&periodMonth=2026-03-01",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed.status_code == 200
        assert listed.json()["data"]["total"] == 1
        row_data = listed.json()["data"]["list"][0]
        assert row_data["gmv"] == "200.000"
        assert row_data["payment"] == "140.000"
        assert row_data["cost_platforms"] == "60.000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_store_month_rejects_non_success_batch() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/3000/calculate-fact-store",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_store_month_forbidden_for_unauthorized_editor() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "editor", "editor123")
        response = client.post(
            "/api/v1/imports/batches/2000/calculate-fact-store",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_calculate_fact_store_month_requires_login() -> None:
    client, db = _build_client()
    try:
        response = client.post("/api/v1/imports/batches/1000/calculate-fact-store")
        assert response.status_code == 401
        assert response.json()["code"] == 40100
    finally:
        app.dependency_overrides.clear()
        db.close()
