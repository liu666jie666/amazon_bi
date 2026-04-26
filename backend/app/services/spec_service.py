from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.exc import DataError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import StatementError
from sqlalchemy.orm import Session

from app.models.listing import ProductListing
from app.models.spec import Spec
from app.models.spec import SpecRule

VALID_RULE_TYPES = {"EXACT", "PREFIX", "REGEX"}
MAX_DECIMAL_INTEGER_PART = 10**15


class SpecError(Exception):
    pass


class SpecNotFoundError(SpecError):
    pass


class SpecValidationError(SpecError):
    pass


def _validate_binary_flag(value: int, name: str) -> None:
    if value not in {0, 1}:
        raise SpecValidationError(f"invalid {name}")


def _validate_rule_type(rule_type: str) -> str:
    normalized = rule_type.upper()
    if normalized not in VALID_RULE_TYPES:
        raise SpecValidationError("invalid rule_type")
    return normalized


def _normalize_decimal(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    normalized = value.quantize(Decimal("0.001"))
    if abs(normalized) >= MAX_DECIMAL_INTEGER_PART:
        raise SpecValidationError("decimal out of range for DECIMAL(18,3)")
    return normalized


def create_spec(db: Session, payload: dict[str, Any]) -> Spec:
    _validate_binary_flag(payload.get("is_active", 1), "is_active")
    payload["unit_product_cost"] = _normalize_decimal(payload.get("unit_product_cost"))
    payload["unit_intl_fee"] = _normalize_decimal(payload.get("unit_intl_fee"))

    spec = Spec(**payload)
    db.add(spec)
    try:
        db.commit()
    except (DataError, StatementError) as exc:
        db.rollback()
        detail = str(getattr(exc, "orig", exc))
        raise SpecValidationError(f"invalid decimal value: {detail}")
    db.refresh(spec)
    return spec


def list_specs(db: Session) -> list[Spec]:
    stmt = select(Spec).order_by(Spec.priority.asc(), Spec.id.asc())
    return list(db.scalars(stmt).all())


def get_spec(db: Session, spec_id: int) -> Spec:
    spec = db.scalar(select(Spec).where(Spec.id == spec_id))
    if spec is None:
        raise SpecNotFoundError("spec not found")
    return spec


def update_spec(db: Session, spec: Spec, payload: dict[str, Any]) -> Spec:
    if "spec_name_std" in payload and payload["spec_name_std"] is None:
        raise SpecValidationError("spec_name_std cannot be null")
    if "marketplace" in payload and payload["marketplace"] is None:
        raise SpecValidationError("marketplace cannot be null")
    if "is_active" in payload and payload["is_active"] is not None:
        _validate_binary_flag(payload["is_active"], "is_active")

    if "unit_product_cost" in payload:
        payload["unit_product_cost"] = _normalize_decimal(payload["unit_product_cost"])
    if "unit_intl_fee" in payload:
        payload["unit_intl_fee"] = _normalize_decimal(payload["unit_intl_fee"])

    for key, value in payload.items():
        setattr(spec, key, value)

    try:
        db.commit()
    except (DataError, StatementError) as exc:
        db.rollback()
        detail = str(getattr(exc, "orig", exc))
        raise SpecValidationError(f"invalid decimal value: {detail}")
    db.refresh(spec)
    return spec


def delete_spec(db: Session, spec_id: int) -> None:
    spec = db.scalar(select(Spec).where(Spec.id == spec_id))
    if spec is None:
        raise SpecNotFoundError("spec not found")

    # Keep TASK-04 delete behavior compatible after TASK-05 introduced listing.spec_id FK.
    db.execute(
        update(ProductListing)
        .where(ProductListing.spec_id == spec_id)
        .values(spec_id=None)
    )
    db.execute(delete(SpecRule).where(SpecRule.spec_id == spec_id))
    db.delete(spec)
    db.commit()


def patch_spec_active(db: Session, spec_id: int, is_active: int) -> Spec:
    _validate_binary_flag(is_active, "is_active")
    spec = get_spec(db, spec_id)
    spec.is_active = is_active
    db.commit()
    db.refresh(spec)
    return spec


def create_spec_rule(db: Session, spec_id: int, payload: dict[str, Any]) -> SpecRule:
    _ = get_spec(db, spec_id)
    payload["rule_type"] = _validate_rule_type(payload["rule_type"])
    _validate_binary_flag(payload.get("ignore_case", 1), "ignore_case")
    _validate_binary_flag(payload.get("is_active", 1), "is_active")

    rule = SpecRule(spec_id=spec_id, **payload)
    db.add(rule)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise SpecValidationError("duplicate rule")
    db.refresh(rule)
    return rule


def list_spec_rules(db: Session, spec_id: int) -> list[SpecRule]:
    _ = get_spec(db, spec_id)
    stmt = (
        select(SpecRule)
        .where(SpecRule.spec_id == spec_id)
        .order_by(SpecRule.priority.asc(), SpecRule.id.asc())
    )
    return list(db.scalars(stmt).all())


def get_spec_rule(db: Session, rule_id: int) -> SpecRule:
    rule = db.scalar(select(SpecRule).where(SpecRule.id == rule_id))
    if rule is None:
        raise SpecNotFoundError("spec_rule not found")
    return rule


def update_spec_rule(db: Session, rule: SpecRule, payload: dict[str, Any]) -> SpecRule:
    if "rule_type" in payload and payload["rule_type"] is None:
        raise SpecValidationError("rule_type cannot be null")
    if "pattern_text" in payload and payload["pattern_text"] is None:
        raise SpecValidationError("pattern_text cannot be null")
    if "rule_type" in payload and payload["rule_type"] is not None:
        payload["rule_type"] = _validate_rule_type(payload["rule_type"])
    if "ignore_case" in payload and payload["ignore_case"] is not None:
        _validate_binary_flag(payload["ignore_case"], "ignore_case")
    if "is_active" in payload and payload["is_active"] is not None:
        _validate_binary_flag(payload["is_active"], "is_active")

    for key, value in payload.items():
        setattr(rule, key, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise SpecValidationError("duplicate rule")
    db.refresh(rule)
    return rule


def delete_spec_rule(db: Session, rule_id: int) -> None:
    rule = get_spec_rule(db, rule_id)
    db.delete(rule)
    db.commit()


def patch_spec_rule_active(db: Session, rule_id: int, is_active: int) -> SpecRule:
    _validate_binary_flag(is_active, "is_active")
    rule = get_spec_rule(db, rule_id)
    rule.is_active = is_active
    db.commit()
    db.refresh(rule)
    return rule


def reorder_spec_rules(db: Session, spec_id: int, items: Sequence[dict[str, int]]) -> list[SpecRule]:
    _ = get_spec(db, spec_id)
    if not items:
        raise SpecValidationError("items cannot be empty")

    rule_ids = [item["rule_id"] for item in items]
    if len(rule_ids) != len(set(rule_ids)):
        raise SpecValidationError("duplicate rule_id")

    rules = list(
        db.scalars(
            select(SpecRule)
            .where(SpecRule.spec_id == spec_id)
            .where(SpecRule.id.in_(rule_ids))
        ).all()
    )
    if len(rules) != len(rule_ids):
        raise SpecNotFoundError("rule not found")

    priority_map = {item["rule_id"]: item["priority"] for item in items}
    for rule in rules:
        rule.priority = priority_map[rule.id]

    db.commit()
    return list_spec_rules(db, spec_id)
