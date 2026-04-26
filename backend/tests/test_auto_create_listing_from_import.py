from collections.abc import Generator
from datetime import date
from decimal import Decimal

from sqlalchemy import select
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
from app.models.import_job import ImportFile
from app.models.import_job import StgAmzStdRow
from app.models.listing import ProductListing
from app.models.spec import Spec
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
    db.add_all(
        [
            Spec(id=1, spec_name_std="SPEC-1", marketplace="US", priority=1, unit_product_cost=1.000, unit_intl_fee=0.100, is_active=1),
            Spec(id=9, spec_name_std="SPEC-9", marketplace="US", priority=9, unit_product_cost=9.000, unit_intl_fee=0.900, is_active=1),
        ]
    )

    file_item = ImportFile(
        id=100,
        file_name="seed.csv",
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
                status="STANDARDIZED",
                uploaded_by=10,
            ),
            ImportBatch(
                id=2000,
                file_id=100,
                store_id=2,
                report_type="FINANCE",
                period_month=date(2026, 3, 1),
                status="STANDARDIZED",
                uploaded_by=10,
            ),
        ]
    )
    db.flush()

    # Existing listings for hit-by-sku/hit-by-asin/non-overwrite checks.
    db.add_all(
        [
            ProductListing(
                id=5001,
                store_id=1,
                asin="",
                sku="SKU-EXIST-BLANK",
                title="",
                models_raw=None,
                spec_id=1,
                unit_product_cost=Decimal("2.000"),
                unit_intl_fee=Decimal("0.500"),
                match_status="MANUAL_CONFIRMED",
                status="ENABLED",
            ),
            ProductListing(
                id=5002,
                store_id=1,
                asin="ASIN-HIT",
                sku="SKU-ANY",
                title="Existing By ASIN",
                models_raw="EXISTING-MODEL",
                spec_id=None,
                unit_product_cost=None,
                unit_intl_fee=None,
                match_status="UNMATCHED",
                status="ENABLED",
            ),
            ProductListing(
                id=5003,
                store_id=1,
                asin="ASIN-LOCK",
                sku="SKU-LOCK",
                title="Manual Title",
                models_raw="Manual Model",
                spec_id=9,
                unit_product_cost=Decimal("9.900"),
                unit_intl_fee=Decimal("1.100"),
                match_status="MANUAL_CONFIRMED",
                status="ENABLED",
            ),
        ]
    )
    db.flush()

    db.add_all(
        [
            StgAmzStdRow(
                id=9001,
                batch_id=1000,
                raw_row_id=1,
                store_id=1,
                asin="ASIN-NEW",
                sku="SKU-NEW",
                title="New Listing",
                models="M-NEW",
                spec_id=1,
                asin_product=Decimal("8.888"),
                asin_intl_fee=Decimal("0.888"),
                parse_status="SUCCESS",
                match_status="UNMATCHED",
            ),
            # Same candidate appears twice in one batch, should only create once.
            StgAmzStdRow(
                id=9002,
                batch_id=1000,
                raw_row_id=2,
                store_id=1,
                asin="ASIN-NEW",
                sku="SKU-NEW",
                title="New Listing Duplicate",
                models="M-NEW",
                parse_status="SUCCESS",
                match_status="UNMATCHED",
            ),
            # Hit existing by sku and fill blank fields.
            StgAmzStdRow(
                id=9003,
                batch_id=1000,
                raw_row_id=3,
                store_id=1,
                asin="ASIN-FILLED",
                sku="SKU-EXIST-BLANK",
                title="Filled Title",
                models="Filled Model",
                parse_status="SUCCESS",
                match_status="UNMATCHED",
            ),
            # Hit existing by asin.
            StgAmzStdRow(
                id=9004,
                batch_id=1000,
                raw_row_id=4,
                store_id=1,
                asin="ASIN-HIT",
                sku="SKU-NOT-EXIST",
                title="Keep Existing",
                models="Keep Existing",
                spec_id=1,
                asin_product=Decimal("3.333"),
                asin_intl_fee=Decimal("0.333"),
                parse_status="SUCCESS",
                match_status="UNMATCHED",
            ),
            # Existing non-empty fields should not be overwritten.
            StgAmzStdRow(
                id=9005,
                batch_id=1000,
                raw_row_id=5,
                store_id=1,
                asin="ASIN-LOCK-NEW",
                sku="SKU-LOCK",
                title="Should Not Override",
                models="Should Not Override",
                parse_status="SUCCESS",
                match_status="UNMATCHED",
            ),
            # Candidate row with missing sku cannot be created with current listing schema.
            StgAmzStdRow(
                id=9006,
                batch_id=1000,
                raw_row_id=6,
                store_id=1,
                asin="ASIN-ONLY",
                sku=None,
                title="Asin Only",
                models="M-ASIN",
                parse_status="SUCCESS",
                match_status="UNMATCHED",
            ),
            # Non-success row should not be processed.
            StgAmzStdRow(
                id=9007,
                batch_id=1000,
                raw_row_id=7,
                store_id=1,
                asin="ASIN-FAILED",
                sku="SKU-FAILED",
                title="Failed Parse",
                models="M-FAILED",
                parse_status="FAILED",
                match_status="UNMATCHED",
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


def test_auto_create_listings_success_and_result_stats() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["batch_id"] == 1000
        assert data["scanned_rows"] == 6
        assert data["candidate_rows"] == 6
        assert data["created_rows"] == 1
        assert data["updated_rows"] == 2
        assert data["hit_existing_rows"] == 4
        assert data["skipped_rows"] == 1
        assert data["error_rows"] == 0

        result_response = client.get(
            "/api/v1/imports/batches/1000/auto-create-listings/result",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert result_response.status_code == 200
        assert result_response.json()["data"] == data
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_should_create_once_for_duplicate_rows() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        listing_rows = list(
            db.scalars(
                select(ProductListing)
                .where(ProductListing.store_id == 1)
                .where(ProductListing.sku == "SKU-NEW")
            ).all()
        )
        assert len(listing_rows) == 1
        assert listing_rows[0].spec_id == 1
        assert str(listing_rows[0].unit_product_cost) == "8.888"
        assert str(listing_rows[0].unit_intl_fee) == "0.888"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_should_fill_blank_fields_only() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        filled = db.scalar(select(ProductListing).where(ProductListing.id == 5001))
        assert filled is not None
        assert filled.asin == "ASIN-FILLED"
        assert filled.title == "Filled Title"
        assert filled.models_raw == "Filled Model"

        asin_hit = db.scalar(select(ProductListing).where(ProductListing.id == 5002))
        assert asin_hit is not None
        assert asin_hit.spec_id == 1
        assert str(asin_hit.unit_product_cost) == "3.333"
        assert str(asin_hit.unit_intl_fee) == "0.333"

        locked = db.scalar(select(ProductListing).where(ProductListing.id == 5003))
        assert locked is not None
        assert locked.asin == "ASIN-LOCK"
        assert locked.title == "Manual Title"
        assert locked.models_raw == "Manual Model"
        assert str(locked.unit_product_cost) == "9.900"
        assert str(locked.unit_intl_fee) == "1.100"
        assert locked.spec_id == 9
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_should_be_idempotent_when_repeated() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        first = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        second = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert first.status_code == 200
        assert second.status_code == 200
        assert first.json()["data"]["created_rows"] == 1
        assert second.json()["data"]["created_rows"] == 0

        listing_rows = list(
            db.scalars(
                select(ProductListing)
                .where(ProductListing.store_id == 1)
                .where(ProductListing.sku == "SKU-NEW")
            ).all()
        )
        assert len(listing_rows) == 1
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_editor_forbidden_for_unauthorized_store() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "editor", "editor123")
        response = client.post(
            "/api/v1/imports/batches/2000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_operator_forbidden() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "operator", "operator123")
        response = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_requires_login() -> None:
    client, db = _build_client()
    try:
        response = client.post("/api/v1/imports/batches/1000/auto-create-listings")
        assert response.status_code == 401
        assert response.json()["code"] == 40100
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_invalid_batch_returns_404() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/9999/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 404
        assert response.json()["code"] == 40400
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_result_requires_login() -> None:
    client, db = _build_client()
    try:
        response = client.get("/api/v1/imports/batches/1000/auto-create-listings/result")
        assert response.status_code == 401
        assert response.json()["code"] == 40100
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_result_forbidden_for_unauthorized_editor() -> None:
    client, db = _build_client()
    try:
        admin = _login(client, "admin", "admin123")
        editor = _login(client, "editor", "editor123")
        run_resp = client.post(
            "/api/v1/imports/batches/2000/auto-create-listings",
            headers={"Authorization": f"Bearer {admin}"},
        )
        assert run_resp.status_code == 200

        response = client.get(
            "/api/v1/imports/batches/2000/auto-create-listings/result",
            headers={"Authorization": f"Bearer {editor}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == 40300
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_should_not_change_batch_status() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        before = db.scalar(select(ImportBatch).where(ImportBatch.id == 1000))
        assert before is not None
        assert before.status == "STANDARDIZED"

        response = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        after = db.scalar(select(ImportBatch).where(ImportBatch.id == 1000))
        assert after is not None
        assert after.status == "STANDARDIZED"
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_auto_create_listings_asin_only_row_is_skipped() -> None:
    client, db = _build_client()
    try:
        token = _login(client, "admin", "admin123")
        response = client.post(
            "/api/v1/imports/batches/1000/auto-create-listings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["skipped_rows"] >= 1

        asin_only = list(
            db.scalars(
                select(ProductListing)
                .where(ProductListing.store_id == 1)
                .where(ProductListing.asin == "ASIN-ONLY")
            ).all()
        )
        assert len(asin_only) == 0
    finally:
        app.dependency_overrides.clear()
        db.close()
