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
from app.models.audit_log import AuditLog
from app.models.auth import SysRole
from app.models.auth import SysUser
from app.models.auth import SysUserRole
from app.models.base import Base
from app.models.fact import FactProductMonth
from app.models.fact import FactStoreMonth
from app.models.import_job import ImportBatch
from app.models.import_job import ImportBatchAutoListingResult
from app.models.import_job import ImportFile
from app.models.import_job import ImportSheet
from app.models.import_job import RawSourceCell
from app.models.import_job import RawSourceRow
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

    db.add(Store(id=1, store_code="S-1", store_name="Store 1", marketplace="US", currency_code="USD", status="ENABLED"))
    db.flush()
    db.add(StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"))

    db.add(
        ImportFile(
            id=100,
            file_name="delete.csv",
            file_ext="csv",
            file_size=10,
            file_hash="hash-delete",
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
            ImportBatch(id=1000, file_id=100, store_id=1, report_type="FINANCE", period_month=date(2026, 3, 1), status="COVERED", uploaded_by=10),
            ImportBatch(id=1001, file_id=100, store_id=1, report_type="FINANCE", period_month=date(2026, 3, 1), status="SUCCESS", uploaded_by=10),
            ImportBatch(id=2000, file_id=100, store_id=1, report_type="FINANCE", period_month=date(2026, 4, 1), status="COVERED", uploaded_by=10),
            ImportBatch(id=2001, file_id=100, store_id=1, report_type="FINANCE", period_month=date(2026, 4, 1), status="SUCCESS", uploaded_by=10),
            ImportBatch(id=2100, file_id=100, store_id=1, report_type="FINANCE", period_month=date(2026, 4, 1), status="COVERED", uploaded_by=10),
            ImportBatch(id=4000, file_id=100, store_id=1, report_type="FINANCE", period_month=date(2026, 6, 1), status="MATCHING", uploaded_by=10),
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
                asin="A-COVERED",
                sku="S-COVERED",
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
                is_active=0,
                is_deleted=0,
            ),
            FactProductMonth(
                id=2,
                batch_id=1001,
                store_id=1,
                period_month=date(2026, 3, 1),
                asin="A-ACTIVE-1",
                sku="S-ACTIVE-1",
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
            FactProductMonth(
                id=3,
                batch_id=2000,
                store_id=1,
                period_month=date(2026, 4, 1),
                asin="A-PREV",
                sku="S-PREV",
                gmv=Decimal("30.000"),
                payment=Decimal("21.000"),
                cost_platforms=Decimal("9.000"),
                sales_num=Decimal("3.000"),
                sales_net=Decimal("3.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                marketing_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory=Decimal("3.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("1.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("3.000"),
                total_product_cost=Decimal("3.000"),
                total_intl_fee=Decimal("3.000"),
                total_cost=Decimal("15.000"),
                gross_profit=Decimal("15.000"),
                estimated_gross_profit=Decimal("15.000"),
                is_active=0,
                is_deleted=0,
            ),
            FactProductMonth(
                id=4,
                batch_id=2001,
                store_id=1,
                period_month=date(2026, 4, 1),
                asin="A-TARGET",
                sku="S-TARGET",
                gmv=Decimal("40.000"),
                payment=Decimal("28.000"),
                cost_platforms=Decimal("12.000"),
                sales_num=Decimal("4.000"),
                sales_net=Decimal("4.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("0.000"),
                amz_fee=Decimal("0.000"),
                marketing_fee=Decimal("0.000"),
                ad_fee=Decimal("0.000"),
                inventory=Decimal("4.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                unit_product_cost=Decimal("1.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("4.000"),
                total_product_cost=Decimal("4.000"),
                total_intl_fee=Decimal("4.000"),
                total_cost=Decimal("20.000"),
                gross_profit=Decimal("20.000"),
                estimated_gross_profit=Decimal("20.000"),
                is_active=1,
                is_deleted=0,
            ),
            FactStoreMonth(
                id=1,
                batch_id=2000,
                store_id=1,
                period_month=date(2026, 4, 1),
                gmv=Decimal("30.000"),
                payment=Decimal("21.000"),
                cost_platforms=Decimal("9.000"),
                sales_num=Decimal("3.000"),
                inventory=Decimal("3.000"),
                inventory_disposal=Decimal("0.000"),
                total_product_cost=Decimal("3.000"),
                total_intl_fee=Decimal("3.000"),
                total_cost=Decimal("15.000"),
                gross_profit=Decimal("15.000"),
                estimated_gross_profit=Decimal("15.000"),
                is_active=0,
                is_deleted=0,
            ),
            FactStoreMonth(
                id=2,
                batch_id=2001,
                store_id=1,
                period_month=date(2026, 4, 1),
                gmv=Decimal("40.000"),
                payment=Decimal("28.000"),
                cost_platforms=Decimal("12.000"),
                sales_num=Decimal("4.000"),
                inventory=Decimal("4.000"),
                inventory_disposal=Decimal("0.000"),
                total_product_cost=Decimal("4.000"),
                total_intl_fee=Decimal("4.000"),
                total_cost=Decimal("20.000"),
                gross_profit=Decimal("20.000"),
                estimated_gross_profit=Decimal("20.000"),
                is_active=1,
                is_deleted=0,
            ),
        ]
    )

    db.add(ImportSheet(id=1, batch_id=2001, sheet_no=1, sheet_name="Sheet1", header_row_count=1, data_start_row_no=2, total_rows=2, total_cols=2))
    db.flush()
    db.add(RawSourceRow(id=1, batch_id=2001, sheet_id=1, row_no=2, row_type="DETAIL", raw_json='{"asin":"X"}', raw_text="X"))
    db.flush()
    db.add(RawSourceCell(id=1, row_id=1, col_index=1, header_path="asin", original_header="ASIN", cell_type="TEXT", cell_text="X"))
    db.add(StgAmzStdRow(id=1, batch_id=2001, raw_row_id=1, store_id=1, asin="A-TARGET", sku="S-TARGET", parse_status="SUCCESS", match_status="AUTO_MATCHED"))
    db.add(ImportBatchAutoListingResult(id=1, batch_id=2001, scanned_rows=1, candidate_rows=1, executed_by=10))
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


def test_delete_non_active_batch_should_not_change_current_active() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.delete(
            "/api/v1/imports/batches/1000",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200

        deleted_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 1000))
        active_row = db.scalar(select(FactProductMonth).where(FactProductMonth.batch_id == 1001))
        assert deleted_batch is not None and deleted_batch.status == "DELETED"
        assert active_row is not None and active_row.is_active == 1
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_delete_active_batch_should_restore_previous_batch_and_write_audit() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.delete(
            "/api/v1/imports/batches/2001",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200

        target_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 2001))
        previous_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 2000))
        no_fact_batch = db.scalar(select(ImportBatch).where(ImportBatch.id == 2100))
        assert target_batch is not None and target_batch.status == "DELETED"
        assert previous_batch is not None and previous_batch.status == "SUCCESS"
        assert no_fact_batch is not None and no_fact_batch.status == "COVERED"
        assert target_batch.previous_active_batch_id == 2000

        target_product = db.scalar(select(FactProductMonth).where(FactProductMonth.batch_id == 2001))
        previous_product = db.scalar(select(FactProductMonth).where(FactProductMonth.batch_id == 2000))
        target_store = db.scalar(select(FactStoreMonth).where(FactStoreMonth.batch_id == 2001))
        previous_store = db.scalar(select(FactStoreMonth).where(FactStoreMonth.batch_id == 2000))
        assert target_product is None
        assert target_store is None
        assert previous_product is not None and previous_product.is_active == 1
        assert previous_store is not None and previous_store.is_active == 1

        stg_count = db.query(StgAmzStdRow).filter(StgAmzStdRow.batch_id == 2001).count()
        raw_row_count = db.query(RawSourceRow).filter(RawSourceRow.batch_id == 2001).count()
        auto_create_count = db.query(ImportBatchAutoListingResult).filter(ImportBatchAutoListingResult.batch_id == 2001).count()
        audit_count = (
            db.query(AuditLog)
            .filter(AuditLog.biz_type == "IMPORT_BATCH")
            .filter(AuditLog.biz_id == 2001)
            .count()
        )
        assert stg_count == 0
        assert raw_row_count == 0
        assert auto_create_count == 0
        assert audit_count == 1
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_editor_cannot_delete_batch() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "editor", "editor123")
        resp = client.delete(
            "/api/v1/imports/batches/1001",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_delete_invalid_status_batch_should_return_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.delete(
            "/api/v1/imports/batches/4000",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40000
    finally:
        app.dependency_overrides.clear()
        db.close()
