from __future__ import annotations

import uuid

from fastapi import Query
from fastapi.testclient import TestClient

from app.api import health as health_api
from app.main import app


# Test-only endpoints to verify global exception handlers.
if not any(route.path == "/_test/validation" for route in app.routes):
    @app.get("/_test/validation")
    def _test_validation(value: int = Query(...)) -> dict[str, int]:
        return {"value": value}

if not any(route.path == "/_test/error" for route in app.routes):
    @app.get("/_test/error")
    def _test_error() -> None:
        raise RuntimeError("boom")


client = TestClient(app)
client_no_raise = TestClient(app, raise_server_exceptions=False)


def test_health_check_success() -> None:
    response = client.get("/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["code"] == 0
    assert payload["message"] == "success"
    assert payload["data"]["status"] == "success"
    assert payload["requestId"]


def test_health_api_prefix_success() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["status"] == "success"


def test_request_id_passthrough_when_client_provided() -> None:
    request_id = "req-task01-001"
    response = client.get("/health", headers={"X-Request-ID": request_id})
    assert response.status_code == 200

    payload = response.json()
    assert payload["requestId"] == request_id
    assert response.headers["X-Request-ID"] == request_id


def test_request_id_generated_when_missing() -> None:
    response = client.get("/health")
    assert response.status_code == 200

    payload = response.json()
    generated_id = payload["requestId"]
    assert generated_id
    assert response.headers["X-Request-ID"] == generated_id
    uuid.UUID(generated_id)


def test_request_id_accepts_long_value_boundary() -> None:
    request_id = "x" * 256
    response = client.get("/health", headers={"X-Request-ID": request_id})
    assert response.status_code == 200

    payload = response.json()
    assert payload["requestId"] == request_id


def test_openapi_docs_available() -> None:
    docs_response = client.get("/docs")
    assert docs_response.status_code == 200

    openapi_response = client.get("/openapi.json")
    assert openapi_response.status_code == 200
    schema = openapi_response.json()
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/readiness" in schema["paths"]
    assert "/health" not in schema["paths"]


def test_not_found_uses_unified_response() -> None:
    response = client.get("/not-found")
    assert response.status_code == 404

    payload = response.json()
    assert payload["code"] == 40400
    assert payload["message"] == "not found"
    assert payload["requestId"]


def test_validation_error_uses_unified_response() -> None:
    response = client.get("/_test/validation", params={"value": "not-int"})
    assert response.status_code == 422

    payload = response.json()
    assert payload["code"] == 42200
    assert payload["message"] == "validation error"
    assert payload["requestId"]
    assert payload["data"]["errors"]


def test_unhandled_exception_uses_unified_response() -> None:
    response = client_no_raise.get("/_test/error")
    assert response.status_code == 500

    payload = response.json()
    assert payload["code"] == 50000
    assert payload["message"] == "internal server error"
    assert payload["requestId"]


def test_readiness_skip_dependency_checks_by_default() -> None:
    response = client.get("/api/v1/readiness")
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["status"] == "ready"
    assert payload["data"]["dependencies"] == {"mysql": "skipped", "redis": "skipped"}


def test_readiness_dependency_failure_returns_503(monkeypatch) -> None:
    monkeypatch.setattr(health_api, "_check_mysql", lambda: (_ for _ in ()).throw(RuntimeError("db down")))
    monkeypatch.setattr(health_api, "_check_redis", lambda: True)

    response = client.get("/api/v1/readiness", params={"check_dependencies": True})
    assert response.status_code == 503
    payload = response.json()
    assert payload["code"] == 50300
    assert payload["message"] == "service not ready"
    assert payload["data"]["status"] == "not_ready"
    assert payload["data"]["dependencies"]["mysql"] == "down"
    assert payload["data"]["dependencies"]["redis"] == "up"
