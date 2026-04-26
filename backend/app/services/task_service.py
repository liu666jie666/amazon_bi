import json
from collections.abc import Callable
from datetime import date
from datetime import datetime
from typing import Any

from sqlalchemy import and_
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.job_task import JobTask

TASK_STATUS = {"PENDING", "RUNNING", "SUCCESS", "FAILED", "CANCELLED"}


class JobTaskError(Exception):
    pass


class JobTaskValidationError(JobTaskError):
    pass


class JobTaskNotFoundError(JobTaskError):
    pass


class JobTaskForbiddenError(JobTaskError):
    pass


def _json_safe_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _json_dumps_safe(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=_json_safe_default)


def run_tracked_task(
    db: Session,
    *,
    task_type: str,
    biz_id: int,
    created_by: int,
    request_data: dict[str, Any],
    runner: Callable[[], Any],
) -> tuple[JobTask, Any]:
    task = JobTask(
        task_type=task_type,
        biz_id=biz_id,
        status="PENDING",
        request_json=_json_dumps_safe(request_data),
        created_by=created_by,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    task.status = "RUNNING"
    db.commit()

    try:
        result = runner()
        task.status = "SUCCESS"
        task.error_message = None
        task.result_json = _json_dumps_safe(result)
        db.add(
            AuditLog(
                user_id=created_by,
                action_type=f"TASK_{task_type}",
                biz_type="JOB_TASK",
                biz_id=task.id,
                request_data=task.request_json,
                result_data=task.result_json,
            )
        )
        db.commit()
        db.refresh(task)
        return task, result
    except Exception as exc:
        db.rollback()
        fresh = db.get(JobTask, task.id)
        if fresh is None:
            raise
        if fresh.status != "CANCELLED":
            fresh.status = "FAILED"
            fresh.error_message = str(exc)[:1000]
            db.add(
                AuditLog(
                    user_id=created_by,
                    action_type=f"TASK_{task_type}",
                    biz_type="JOB_TASK",
                    biz_id=fresh.id,
                    request_data=fresh.request_json,
                    result_data=_json_dumps_safe({"error_message": fresh.error_message}),
                )
            )
            db.commit()
        raise


def get_task_for_user(db: Session, *, task_id: int, user_id: int, roles: list[str]) -> JobTask:
    task = db.get(JobTask, task_id)
    if task is None:
        raise JobTaskNotFoundError("task not found")
    if "ADMIN" not in roles and task.created_by != user_id:
        raise JobTaskForbiddenError("forbidden")
    return task


def list_tasks_for_user(
    db: Session,
    *,
    user_id: int,
    roles: list[str],
    page_no: int,
    page_size: int,
    filters: dict[str, Any],
) -> tuple[list[JobTask], int]:
    stmt = select(JobTask)
    count_stmt = select(func.count(JobTask.id))

    clauses = []
    if "ADMIN" not in roles:
        clauses.append(JobTask.created_by == user_id)
    if filters.get("task_type"):
        clauses.append(JobTask.task_type == str(filters["task_type"]).strip())
    if filters.get("status"):
        status = str(filters["status"]).upper()
        if status not in TASK_STATUS:
            raise JobTaskValidationError("invalid task status")
        clauses.append(JobTask.status == status)
    if filters.get("biz_id") is not None:
        clauses.append(JobTask.biz_id == int(filters["biz_id"]))

    if clauses:
        stmt = stmt.where(and_(*clauses))
        count_stmt = count_stmt.where(and_(*clauses))

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(JobTask.id.desc())
            .offset((page_no - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return rows, total


def cancel_task_for_user(db: Session, *, task_id: int, user_id: int, roles: list[str]) -> JobTask:
    task = get_task_for_user(db, task_id=task_id, user_id=user_id, roles=roles)
    if task.status not in {"PENDING", "RUNNING"}:
        raise JobTaskValidationError("task cannot be cancelled")

    task.status = "CANCELLED"
    task.error_message = "cancelled by user"
    db.add(
        AuditLog(
            user_id=user_id,
            action_type="TASK_CANCEL",
            biz_type="JOB_TASK",
            biz_id=task.id,
            request_data=task.request_json,
            result_data=_json_dumps_safe({"status": task.status}),
        )
    )
    db.commit()
    db.refresh(task)
    return task
