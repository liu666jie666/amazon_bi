from typing import Any


def success_response(data: Any = None, request_id: str = "", message: str = "success") -> dict[str, Any]:
    return {
        "code": 0,
        "message": message,
        "data": data if data is not None else {},
        "requestId": request_id,
    }


def error_response(
    code: int,
    message: str,
    request_id: str,
    data: Any = None,
) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "data": data if data is not None else {},
        "requestId": request_id,
    }
