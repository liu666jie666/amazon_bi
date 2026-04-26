from collections.abc import Generator
from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine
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
    db.flush()

    db.add(
        ImportFile(
            id=100,
            file_name="cover.csv",
            file_ext="csv",
            file_size=10,
            file_hash="hash",
            mime_type="text/csv",
            storage_type="DB",
            storage_path=None,
            file_binary=b"seed",
            uploaded_by=10,
        )
    )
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
                id=1001,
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
                period_month=date(2026, 5, 1),
                status="SUCCESS",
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
                asin="A-OLD",
                sku="S-OLD",
                gmv=Decimal("10.000"),
                payment=Decimal("7.000"),
                cost_platforms=Decimal("3.000"),
                sales_num=Decimal("1.000"),
                sales_net=Decimal("1.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                marketing_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory=Decimal("1.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("1.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("1.000"),
                total_product_cost=Decimal("1.000"),
                total_intl_fee=Decimal("1.000"),
                total_cost=Decimal("5.000"),
                gross_profit=Decimal("5.000"),
                estimated_gross_profit=Decimal("5.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactProductMonth(
                id=2,
                batch_id=1001,
                store_id=1,
                period_month=date(2026, 3, 1),
                asin="A-NEW",
                sku="S-NEW",
                gmv=Decimal("20.000"),
                payment=Decimal("14.000"),
                cost_platforms=Decimal("6.000"),
                sales_num=Decimal("2.000"),
                sales_net=Decimal("2.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                marketing_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory=Decimal("2.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("1.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("2.000"),
                total_product_cost=Decimal("2.000"),
                total_intl_fee=Decimal("2.000"),
                total_cost=Decimal("10.000"),
                gross_profit=Decimal("10.000"),
                estimated_gross_profit=Decimal("10.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactStoreMonth(
                id=1,
                batch_id=1000,
                store_id=1,
                period_month=date(2026, 3, 1),
                gmv=Decimal("10.000"),
                payment=Decimal("7.000"),
                cost_platforms=Decimal("3.000"),
                sales_num=Decimal("1.000"),
                inventory=Decimal("1.000"),
                inventory_disposal=Decimal("0.000"),
                total_product_cost=Decimal("1.000"),
                total_intl_fee=Decimal("1.000"),
                total_cost=Decimal("5.000"),
                gross_profit=Decimal("5.000"),
                estimated_gross_profit=Decimal("5.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactStoreMonth(
                id=2,
                batch_id=1001,
                store_id=1,
                period_month=date(2026, 3, 1),
                gmv=Decimal("20.000"),
                payment=Decimal("14.000"),
                cost_platforms=Decimal("6.000"),
                sales_num=Decimal("2.000"),
                inventory=Decimal("2.000"),
                inventory_disposal=Decimal("0.000"),
                total_product_cost=Decimal("2.000"),
                total_intl_fee=Decimal("2.000"),
                total_cost=Decimal("10.000"),
                gross_profit=Decimal("10.000"),
                estimated_gross_profit=Decimal("10.000"),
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


def test_cover_switch_should_cover_old_batch_and_toggle_active() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.post(
            "/api/v1/imports/batches/1001/cover-switch",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["covered_batches"] == 1

        old_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 1000))
        new_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 1001))
        assert old_batch is not None and old_batch.status == "COVERED"
        assert new_batch is not None and new_batch.previous_active_batch_id == 1000

        old_product = db.scalar(select(FactProductMonth).where(FactProductMonth.batch_id == 1000))
        new_product = db.scalar(select(FactProductMonth).where(FactProductMonth.batch_id == 1001))
        assert old_product is not None and old_product.is_active == 0
        assert new_product is not None and new_product.is_active == 1

        old_store = db.scalar(select(FactStoreMonth).where(FactStoreMonth.batch_id == 1000))
        new_store = db.scalar(select(FactStoreMonth).where(FactStoreMonth.batch_id == 1001))
        assert old_store is not None and old_store.is_active == 0
        assert new_store is not None and new_store.is_active == 1

        listed_default = client.get(
            "/api/v1/imports/batches/1000/fact-product-month?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed_default.status_code == 200
        assert listed_default.json()["data"]["total"] == 0

        listed_inactive = client.get(
            "/api/v1/imports/batches/1000/fact-product-month?pageNo=1&pageSize=20&includeInactive=true",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed_inactive.status_code == 200
        assert listed_inactive.json()["data"]["total"] == 1
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_cover_switch_forbidden_for_unauthorized_editor() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "editor", "editor123")
        resp = client.post(
            "/api/v1/imports/batches/2000/cover-switch",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_cover_switch_should_reject_batch_without_fact_rows() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.post(
            "/api/v1/imports/batches/3000/cover-switch",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()
