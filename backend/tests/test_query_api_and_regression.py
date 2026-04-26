from collections.abc import Generator
from datetime import date
from decimal import Decimal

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
            Store(id=1, store_code="S-1", store_name="Store One", marketplace="US", currency_code="USD", status="ENABLED"),
            Store(id=2, store_code="S-2", store_name="Store Two", marketplace="UK", currency_code="GBP", status="ENABLED"),
        ]
    )
    db.flush()
    db.add_all(
        [
            StoreUser(id=201, store_id=1, user_id=11, status="ENABLED"),
            StoreUser(id=202, store_id=2, user_id=12, status="ENABLED"),
        ]
    )

    file_item = ImportFile(
        id=100,
        file_name="query.csv",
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
                id=1001,
                file_id=100,
                store_id=1,
                report_type="FINANCE",
                period_month=date(2026, 4, 1),
                status="SUCCESS",
                uploaded_by=11,
            ),
            ImportBatch(
                id=2000,
                file_id=100,
                store_id=2,
                report_type="FINANCE",
                period_month=date(2026, 3, 1),
                status="SUCCESS",
                uploaded_by=12,
            ),
        ]
    )

    db.add_all(
        [
            FactProductMonth(
                id=1,
                batch_id=1000,
                store_id=1,
                period_month=date(2026, 3, 1),
                asin="ASIN-A",
                sku="SKU-A",
                title="A",
                gmv=Decimal("100.000"),
                payment=Decimal("70.000"),
                cost_platforms=Decimal("30.000"),
                sales_num=Decimal("10.000"),
                sales_net=Decimal("9.000"),
                sales_refund=Decimal("1.000"),
                fba_fee=Decimal("1.000"),
                amz_fee=Decimal("1.000"),
                marketing_fee=Decimal("5.000"),
                ad_fee=Decimal("1.000"),
                inventory=Decimal("20.000"),
                inventory_clearance=Decimal("1.000"),
                inventory_disposal=Decimal("1.000"),
                inventory_remove=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("4.000"),
                aged_inv_charged_qty=Decimal("2.000"),
                storage_util_surcharge_total=Decimal("3.000"),
                storage_util_charged_qty=Decimal("5.000"),
                sponsored_prod_charged_qty=Decimal("12.000"),
                unit_product_cost=Decimal("2.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("11.000"),
                total_product_cost=Decimal("22.000"),
                total_intl_fee=Decimal("11.000"),
                total_cost=Decimal("63.000"),
                gross_profit=Decimal("37.000"),
                estimated_gross_profit=Decimal("37.000"),
                payment_rate=Decimal("0.700000"),
                profit_rate=Decimal("0.370000"),
                refund_rate=Decimal("0.100000"),
                marketing_rate=Decimal("0.050000"),
                avg_order_price=Decimal("10.000"),
                inventory_gmv_ratio=Decimal("5.000000"),
                turnover_months=Decimal("2.000000"),
                disposal_inventory_rate=Decimal("0.050000"),
                is_active=1,
                is_deleted=0,
            ),
            FactProductMonth(
                id=2,
                batch_id=1001,
                store_id=1,
                period_month=date(2026, 4, 1),
                asin="ASIN-A",
                sku="SKU-A2",
                title="A2",
                gmv=Decimal("50.000"),
                payment=Decimal("30.000"),
                cost_platforms=Decimal("20.000"),
                sales_num=Decimal("5.000"),
                sales_net=Decimal("5.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("1.000"),
                amz_fee=Decimal("1.000"),
                marketing_fee=Decimal("2.000"),
                ad_fee=Decimal("1.000"),
                inventory=Decimal("10.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("1.000"),
                aged_inv_charged_qty=Decimal("1.000"),
                storage_util_surcharge_total=Decimal("2.000"),
                storage_util_charged_qty=Decimal("3.000"),
                sponsored_prod_charged_qty=Decimal("7.000"),
                unit_product_cost=Decimal("2.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("5.000"),
                total_product_cost=Decimal("10.000"),
                total_intl_fee=Decimal("5.000"),
                total_cost=Decimal("35.000"),
                gross_profit=Decimal("15.000"),
                estimated_gross_profit=Decimal("15.000"),
                payment_rate=Decimal("0.600000"),
                profit_rate=Decimal("0.300000"),
                refund_rate=Decimal("0.000000"),
                marketing_rate=Decimal("0.040000"),
                avg_order_price=Decimal("10.000"),
                inventory_gmv_ratio=Decimal("5.000000"),
                turnover_months=Decimal("2.000000"),
                disposal_inventory_rate=Decimal("0.000000"),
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
                title="B",
                gmv=Decimal("20.000"),
                payment=Decimal("10.000"),
                cost_platforms=Decimal("10.000"),
                sales_num=Decimal("2.000"),
                sales_net=Decimal("2.000"),
                sales_refund=Decimal("0.000"),
                fba_fee=Decimal("1.000"),
                amz_fee=Decimal("1.000"),
                marketing_fee=Decimal("1.000"),
                ad_fee=Decimal("0.500"),
                inventory=Decimal("3.000"),
                inventory_clearance=Decimal("0.000"),
                inventory_disposal=Decimal("0.000"),
                inventory_remove=Decimal("0.000"),
                aged_inv_surcharge_total=Decimal("0.000"),
                aged_inv_charged_qty=Decimal("0.000"),
                storage_util_surcharge_total=Decimal("0.000"),
                storage_util_charged_qty=Decimal("0.000"),
                sponsored_prod_charged_qty=Decimal("1.000"),
                unit_product_cost=Decimal("1.000"),
                unit_intl_fee=Decimal("1.000"),
                cost_qty=Decimal("2.000"),
                total_product_cost=Decimal("2.000"),
                total_intl_fee=Decimal("2.000"),
                total_cost=Decimal("14.000"),
                gross_profit=Decimal("6.000"),
                estimated_gross_profit=Decimal("6.000"),
                payment_rate=Decimal("0.500000"),
                profit_rate=Decimal("0.300000"),
                refund_rate=Decimal("0.000000"),
                marketing_rate=Decimal("0.050000"),
                avg_order_price=Decimal("10.000"),
                inventory_gmv_ratio=Decimal("6.666667"),
                turnover_months=Decimal("1.500000"),
                disposal_inventory_rate=Decimal("0.000000"),
                is_active=1,
                is_deleted=0,
            ),
        ]
    )

    db.add_all(
        [
            FactStoreMonth(
                id=101,
                batch_id=1000,
                store_id=1,
                period_month=date(2026, 3, 1),
                gmv=Decimal("100.000"),
                payment=Decimal("70.000"),
                cost_platforms=Decimal("30.000"),
                sales_num=Decimal("10.000"),
                inventory=Decimal("20.000"),
                inventory_disposal=Decimal("1.000"),
                total_product_cost=Decimal("22.000"),
                total_intl_fee=Decimal("11.000"),
                total_cost=Decimal("63.000"),
                gross_profit=Decimal("37.000"),
                estimated_gross_profit=Decimal("37.000"),
                payment_rate=Decimal("0.700000"),
                profit_rate=Decimal("0.370000"),
                refund_rate=Decimal("0.100000"),
                marketing_rate=Decimal("0.050000"),
                avg_order_price=Decimal("10.000"),
                inventory_gmv_ratio=Decimal("5.000000"),
                turnover_months=Decimal("2.000000"),
                disposal_inventory_rate=Decimal("0.050000"),
                is_active=1,
                is_deleted=0,
            ),
            FactStoreMonth(
                id=102,
                batch_id=1001,
                store_id=1,
                period_month=date(2026, 4, 1),
                gmv=Decimal("50.000"),
                payment=Decimal("30.000"),
                cost_platforms=Decimal("20.000"),
                sales_num=Decimal("5.000"),
                inventory=Decimal("10.000"),
                inventory_disposal=Decimal("0.000"),
                total_product_cost=Decimal("10.000"),
                total_intl_fee=Decimal("5.000"),
                total_cost=Decimal("35.000"),
                gross_profit=Decimal("15.000"),
                estimated_gross_profit=Decimal("15.000"),
                payment_rate=Decimal("0.600000"),
                profit_rate=Decimal("0.300000"),
                refund_rate=Decimal("0.000000"),
                marketing_rate=Decimal("0.040000"),
                avg_order_price=Decimal("10.000"),
                inventory_gmv_ratio=Decimal("5.000000"),
                turnover_months=Decimal("2.000000"),
                disposal_inventory_rate=Decimal("0.000000"),
                is_active=1,
                is_deleted=0,
            ),
            FactStoreMonth(
                id=201,
                batch_id=2000,
                store_id=2,
                period_month=date(2026, 3, 1),
                gmv=Decimal("20.000"),
                payment=Decimal("10.000"),
                cost_platforms=Decimal("10.000"),
                sales_num=Decimal("2.000"),
                inventory=Decimal("3.000"),
                inventory_disposal=Decimal("0.000"),
                total_product_cost=Decimal("2.000"),
                total_intl_fee=Decimal("2.000"),
                total_cost=Decimal("14.000"),
                gross_profit=Decimal("6.000"),
                estimated_gross_profit=Decimal("6.000"),
                payment_rate=Decimal("0.500000"),
                profit_rate=Decimal("0.300000"),
                refund_rate=Decimal("0.000000"),
                marketing_rate=Decimal("0.050000"),
                avg_order_price=Decimal("10.000"),
                inventory_gmv_ratio=Decimal("6.666667"),
                turnover_months=Decimal("1.500000"),
                disposal_inventory_rate=Decimal("0.000000"),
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


def test_product_performance_list_with_filters() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.get(
            "/api/v1/query/product-performance?pageNo=1&pageSize=20&asin=ASIN-A&sortBy=period_month&sortOrder=asc",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        payload = resp.json()["data"]
        assert payload["total"] == 2
        assert payload["list"][0]["period_month"] == "2026-03-01"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_operator_store_scope_enforced() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "operator", "operator123")
        ok_resp = client.get(
            "/api/v1/query/store-performance?pageNo=1&pageSize=20",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["data"]["total"] == 1
        assert ok_resp.json()["data"]["list"][0]["store_id"] == 2

        forbidden = client.get(
            "/api/v1/query/store-performance?storeId=1",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert forbidden.status_code == 403
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_product_profit_chart_structure() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.get(
            "/api/v1/query/product-profit/trends?periodStart=2026-03-01&periodEnd=2026-04-01",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["chartType"] == "trend"
        assert "period_month" in data["dimensions"]
        assert "estimated_gross_profit" in data["metrics"]
        assert len(data["rows"]) == 2
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_store_profit_summary_should_use_non_zero_refund_and_marketing_rates() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.get(
            "/api/v1/query/store-profit/summary?storeId=1&periodStart=2026-03-01&periodEnd=2026-03-01",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["gmv"] == "100.000"
        assert data["refund_rate"] == "0.100000"
        assert data["marketing_rate"] == "0.050000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_asin_search_and_diagnosis() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        search_resp = client.get(
            "/api/v1/query/asin/search?q=ASIN-A",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert search_resp.status_code == 200
        assert search_resp.json()["data"]["list"][0]["asin"] == "ASIN-A"

        diagnosis_resp = client.get(
            "/api/v1/query/asin-diagnosis?asin=ASIN-A",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert diagnosis_resp.status_code == 200
        diagnosis = diagnosis_resp.json()["data"]
        assert diagnosis["asin"] == "ASIN-A"
        assert diagnosis["summary"]["gmv"] == "150.000"
        assert len(diagnosis["trends"]) == 2
        assert diagnosis["sku_pnl"]["profit_sku_count"] >= 1
        assert "platform_side_cost" in diagnosis["cost_composition"]
        assert len(diagnosis["top_contributors"]) >= 1
        assert len(diagnosis["top_drags"]) >= 1
        assert any(item["item"] == "仓库利用率低" for item in diagnosis["major_items"])
        assert any(item["item"] == "存在超龄库存" for item in diagnosis["major_items"])
        assert any(item["item"] == "广告异常" for item in diagnosis["major_items"])
        diagnosis_with_sku = client.get(
            "/api/v1/query/asin-diagnosis?asin=ASIN-A&sku=SKU-A2&keyword=A2",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert diagnosis_with_sku.status_code == 200
        diagnosis_data = diagnosis_with_sku.json()["data"]
        assert diagnosis_data["summary"]["gmv"] == "50.000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_store_diagnosis_and_personal_rank() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        store_diag = client.get(
            "/api/v1/query/store-diagnosis?storeId=1",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert store_diag.status_code == 200
        assert store_diag.json()["data"]["store_name"] == "Store One"
        assert len(store_diag.json()["data"]["top_asins"]) >= 1
        assert "platform_cost_breakdown" in store_diag.json()["data"]
        assert "market_avg_rates" in store_diag.json()["data"]
        assert len(store_diag.json()["data"]["aged_inventory_asins"]) >= 1
        assert len(store_diag.json()["data"]["storage_utilization_asins"]) >= 1
        assert len(store_diag.json()["data"]["ad_efficiency_asins"]) >= 1
        assert isinstance(store_diag.json()["data"]["diagnosis_tips"], list)
        assert store_diag.json()["data"]["inventory_risk_status"] in {"LOW", "MEDIUM", "HIGH"}

        rank_resp = client.get(
            "/api/v1/query/personal-performance/rank?limit=10",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert rank_resp.status_code == 200
        rank_data = rank_resp.json()["data"]
        assert len(rank_data["ranking"]) == 3
        assert rank_data["ranking"][0]["username"] in {"admin", "editor"}
        assert rank_data["ranking"][0]["payment"] is not None
        assert "profit_rate" in rank_data["ranking"][0]
        assert "monthly_trends" in rank_data
        assert rank_data["improvement_status"] in {"持续改善", "基本稳定", "持续承压"}

        rank_store_filtered = client.get(
            "/api/v1/query/personal-performance/rank?limit=10&storeId=2",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert rank_store_filtered.status_code == 200
        store_filtered_data = rank_store_filtered.json()["data"]
        assert len(store_filtered_data["ranking"]) == 1
        assert store_filtered_data["ranking"][0]["username"] == "operator"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_invalid_period_range_returns_400() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.get(
            "/api/v1/query/product-profit/summary?periodStart=2026-05-01&periodEnd=2026-04-01",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 400
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_product_performance_keyword_and_extended_fields() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.get(
            "/api/v1/query/product-performance?pageNo=1&pageSize=20&keyword=SKU-A2",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        payload = resp.json()["data"]
        assert payload["total"] == 1
        row = payload["list"][0]
        assert row["sku"] == "SKU-A2"
        assert row["sales_num"] == "5.000"
        assert row["sales_net"] == "5.000"
        assert row["sales_refund"] == "0.000"
        assert row["marketing_fee"] == "2.000"
        assert row["inventory_disposal"] == "0.000"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_store_performance_keyword_by_store_name() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        resp = client.get(
            "/api/v1/query/store-performance?pageNo=1&pageSize=20&keyword=Store%20Two",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        payload = resp.json()["data"]
        assert payload["total"] == 1
        row = payload["list"][0]
        assert row["store_id"] == 2
        assert row["sales_num"] == "2.000"
        assert row["inventory_disposal"] == "0.000"
    finally:
        app.dependency_overrides.clear()
        db.close()
