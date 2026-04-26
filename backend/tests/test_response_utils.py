from app.core.response import error_response, success_response


def test_success_response_defaults() -> None:
    payload = success_response()
    assert payload == {
        "code": 0,
        "message": "success",
        "data": {},
        "requestId": "",
    }


def test_success_response_with_custom_data() -> None:
    payload = success_response(data={"ok": True}, request_id="rid-1", message="ok")
    assert payload == {
        "code": 0,
        "message": "ok",
        "data": {"ok": True},
        "requestId": "rid-1",
    }


def test_error_response_defaults() -> None:
    payload = error_response(code=40001, message="bad request", request_id="rid-2")
    assert payload == {
        "code": 40001,
        "message": "bad request",
        "data": {},
        "requestId": "rid-2",
    }


def test_error_response_with_data() -> None:
    payload = error_response(
        code=50000,
        message="internal server error",
        request_id="rid-3",
        data={"detail": "x"},
    )
    assert payload == {
        "code": 50000,
        "message": "internal server error",
        "data": {"detail": "x"},
        "requestId": "rid-3",
    }