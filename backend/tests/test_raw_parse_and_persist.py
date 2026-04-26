from collections.abc import Generator
from pathlib import Path

import pytest
from openpyxl import Workbook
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
from app.models.store import Store
from app.models.store import StoreUser
from app.security.jwt_utils import hash_password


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


def _build_multisheet_xlsx_bytes() -> bytes:
    workbook = Workbook()
    ws1 = workbook.active
    ws1.title = "Summary"
    ws1.append(["SKU", "Amount"])
    ws1.append(["A-1", 10.5])

    ws2 = workbook.create_sheet("Detail")
    ws2.append(["SKU", "Qty"])
    ws2.append(["B-1", 3])

    import io

    buf = io.BytesIO()
    workbook.save(buf)
    return buf.getvalue()


def _build_gbk_csv_bytes() -> bytes:
    content = "name,amount\nitem,123.45\n".encode("gbk")
    return content


def _build_tsv_csv_bytes() -> bytes:
    return "sku\tqty\tamount\nA001\t2\t10.5\nA002\t3\t20.1\n".encode("utf-8")


def _build_multi_header_summary_csv_bytes() -> bytes:
    return (
        "商品,商品,金额\n"
        "ASIN,标题,销售额\n"
        "总计,,999.9\n"
        "B0ABC12345,Item A,123.4\n"
        "B0XYZ67890,Item B,456.5\n"
    ).encode("utf-8")

def _create_batch(client, token: str, file_name: str, content: bytes, store_id: int = 1) -> int:
    upload_resp = client.post(
        "/api/v1/imports/files",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (file_name, content, "application/octet-stream")},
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


def test_parse_xlsx_and_persist_raw_success(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "source.xlsx", _fixture_bytes("source.xlsx"), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    sheets_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/sheets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sheets_resp.status_code == 200
    sheets = sheets_resp.json()["data"]
    assert len(sheets) >= 1
    assert sheets[0]["total_rows"] > 0

    rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rows_resp.status_code == 200
    rows = rows_resp.json()["data"]["list"]
    assert rows_resp.json()["data"]["total"] > 0
    assert len(rows) > 0

    cells_resp = client.get(
        f"/api/v1/imports/raw-rows/{rows[0]['id']}/cells",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert cells_resp.status_code == 200
    cells = cells_resp.json()["data"]
    assert len(cells) > 0
    assert any(item["header_path"] for item in cells)


def test_parse_csv_and_query_row_type_filter_success(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "source.csv", _fixture_bytes("source.csv"), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    summary_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20&rowType=DETAIL",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert summary_resp.status_code == 200
    assert summary_resp.json()["data"]["pageNo"] == 1


def test_parse_failure_sets_batch_failed_and_error_message(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "bad.xlsx", b"not-an-xlsx-content", 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "FAILED"
    assert parse_resp.json()["data"]["error_message"]

    detail_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["data"]["status"] == "FAILED"
    assert detail_resp.json()["data"]["error_message"]


def test_editor_cannot_parse_unauthorized_store_batch(client) -> None:
    admin_token = _login(client, "admin", "admin123")
    editor_token = _login(client, "editor", "editor123")

    unauthorized_batch_id = _create_batch(client, admin_token, "source.csv", _fixture_bytes("source.csv"), 2)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{unauthorized_batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert parse_resp.status_code == 403
    assert parse_resp.json()["code"] == 40300


def test_invalid_row_type_returns_400(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "source.csv", _fixture_bytes("source.csv"), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200

    rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20&rowType=BAD",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rows_resp.status_code == 400
    assert rows_resp.json()["code"] == 40000


def test_reparse_same_batch_is_idempotent_for_row_count(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "source.csv", _fixture_bytes("source.csv"), 1)

    first_parse = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert first_parse.status_code == 200
    assert first_parse.json()["data"]["status"] == "RAW_SAVED"

    first_rows = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=1",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert first_rows.status_code == 200
    first_total = first_rows.json()["data"]["total"]

    second_parse = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert second_parse.status_code == 200
    assert second_parse.json()["data"]["status"] == "RAW_SAVED"

    second_rows = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=1",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert second_rows.status_code == 200
    second_total = second_rows.json()["data"]["total"]
    assert second_total == first_total


def test_list_sheets_and_raw_rows_for_unauthorized_batch_return_403(client) -> None:
    admin_token = _login(client, "admin", "admin123")
    editor_token = _login(client, "editor", "editor123")
    batch_id = _create_batch(client, admin_token, "source.csv", _fixture_bytes("source.csv"), 2)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert parse_resp.status_code == 200

    sheets_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/sheets",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert sheets_resp.status_code == 403
    assert sheets_resp.json()["code"] == 40300

    rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert rows_resp.status_code == 403
    assert rows_resp.json()["code"] == 40300


def test_list_raw_cells_for_unauthorized_batch_row_returns_403(client) -> None:
    admin_token = _login(client, "admin", "admin123")
    editor_token = _login(client, "editor", "editor123")
    batch_id = _create_batch(client, admin_token, "source.csv", _fixture_bytes("source.csv"), 2)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert parse_resp.status_code == 200

    rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=1",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert rows_resp.status_code == 200
    row_id = rows_resp.json()["data"]["list"][0]["id"]

    cells_resp = client.get(
        f"/api/v1/imports/raw-rows/{row_id}/cells",
        headers={"Authorization": f"Bearer {editor_token}"},
    )
    assert cells_resp.status_code == 403
    assert cells_resp.json()["code"] == 40300


def test_parse_multisheet_xlsx_persists_multiple_sheets(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "multi.xlsx", _build_multisheet_xlsx_bytes(), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    sheets_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/sheets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sheets_resp.status_code == 200
    sheets = sheets_resp.json()["data"]
    assert len(sheets) == 2
    assert {item["sheet_name"] for item in sheets} == {"Summary", "Detail"}


def test_parse_gbk_csv_success(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "gbk.csv", _build_gbk_csv_bytes(), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rows_resp.status_code == 200
    assert rows_resp.json()["data"]["total"] >= 2


def test_parse_updates_batch_total_rows(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "source.csv", _fixture_bytes("source.csv"), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    detail_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["data"]["total_rows"] > 0


def test_parse_when_batch_is_parsing_returns_400(client, db_session: Session) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "source.csv", _fixture_bytes("source.csv"), 1)

    db_session.execute(
        update(ImportBatch)
        .where(ImportBatch.id == batch_id)
        .values(status="PARSING")
    )
    db_session.commit()

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 400
    assert parse_resp.json()["code"] == 40000


def test_parse_tab_delimited_csv_content_success(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "tab.csv", _build_tsv_csv_bytes(), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rows_resp.status_code == 200
    row_list = rows_resp.json()["data"]["list"]
    assert len(row_list) > 0

    cells_resp = client.get(
        f"/api/v1/imports/raw-rows/{row_list[0]['id']}/cells",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert cells_resp.status_code == 200
    assert len(cells_resp.json()["data"]) >= 3


def test_parse_multi_header_summary_and_asin_detail_rows(client) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, "multi-header.csv", _build_multi_header_summary_csv_bytes(), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    all_rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=50",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert all_rows_resp.status_code == 200
    assert all_rows_resp.json()["data"]["total"] == 5

    summary_rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20&rowType=SUMMARY",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert summary_rows_resp.status_code == 200
    assert summary_rows_resp.json()["data"]["total"] >= 1

    detail_rows_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/raw-rows?pageNo=1&pageSize=20&rowType=DETAIL",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detail_rows_resp.status_code == 200
    assert detail_rows_resp.json()["data"]["total"] >= 2


@pytest.mark.parametrize(
    "fixture_name,min_rows,min_cols",
    [
        ("source.xlsx", 200, 500),
        ("2026.02-RN-FR.xlsx", 30, 500),
        ("2026.03-Dongna-UK.xlsx", 30, 500),
        ("2026.02-BT.xlsx", 200, 500),
    ],
)
def test_parse_given_xlsx_fixtures_not_collapsed_to_single_cell(
    client,
    fixture_name: str,
    min_rows: int,
    min_cols: int,
) -> None:
    token = _login(client, "admin", "admin123")
    batch_id = _create_batch(client, token, fixture_name, _fixture_bytes(fixture_name), 1)

    parse_resp = client.post(
        f"/api/v1/imports/batches/{batch_id}/parse-raw",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert parse_resp.status_code == 200
    assert parse_resp.json()["data"]["status"] == "RAW_SAVED"

    sheets_resp = client.get(
        f"/api/v1/imports/batches/{batch_id}/sheets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sheets_resp.status_code == 200
    sheets = sheets_resp.json()["data"]
    assert len(sheets) >= 1
    assert sheets[0]["total_rows"] >= min_rows
    assert sheets[0]["total_cols"] >= min_cols
