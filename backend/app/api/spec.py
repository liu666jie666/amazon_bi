from decimal import Decimal

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.api.deps import role_required
from app.core.database import get_db
from app.core.middleware import get_request_id
from app.core.response import success_response
from app.models.spec import Spec
from app.models.spec import SpecRule
from app.schemas.spec import SpecActivePatchRequest
from app.schemas.spec import SpecCreateRequest
from app.schemas.spec import SpecRuleActivePatchRequest
from app.schemas.spec import SpecRuleCreateRequest
from app.schemas.spec import SpecRuleReorderRequest
from app.schemas.spec import SpecRuleUpdateRequest
from app.schemas.spec import SpecUpdateRequest
from app.services.spec_service import SpecNotFoundError
from app.services.spec_service import SpecValidationError
from app.services.spec_service import create_spec
from app.services.spec_service import create_spec_rule
from app.services.spec_service import delete_spec
from app.services.spec_service import delete_spec_rule
from app.services.spec_service import get_spec
from app.services.spec_service import get_spec_rule
from app.services.spec_service import list_spec_rules
from app.services.spec_service import list_specs
from app.services.spec_service import patch_spec_active
from app.services.spec_service import patch_spec_rule_active
from app.services.spec_service import reorder_spec_rules
from app.services.spec_service import update_spec
from app.services.spec_service import update_spec_rule

router = APIRouter(tags=["spec"])


def _decimal_to_str(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format(value, "f")


def _spec_to_dict(spec: Spec) -> dict:
    return {
        "id": spec.id,
        "spec_name_std": spec.spec_name_std,
        "marketplace": spec.marketplace,
        "priority": spec.priority,
        "unit_product_cost": _decimal_to_str(spec.unit_product_cost),
        "unit_intl_fee": _decimal_to_str(spec.unit_intl_fee),
        "is_active": spec.is_active,
        "remark": spec.remark,
        "created_at": spec.created_at.isoformat() if spec.created_at else None,
        "updated_at": spec.updated_at.isoformat() if spec.updated_at else None,
    }


def _rule_to_dict(rule: SpecRule) -> dict:
    return {
        "id": rule.id,
        "spec_id": rule.spec_id,
        "rule_type": rule.rule_type,
        "pattern_text": rule.pattern_text,
        "ignore_case": rule.ignore_case,
        "priority": rule.priority,
        "is_active": rule.is_active,
        "remark": rule.remark,
        "created_at": rule.created_at.isoformat() if rule.created_at else None,
        "updated_at": rule.updated_at.isoformat() if rule.updated_at else None,
    }


@router.post("/specs", summary="Create Spec")
def create_spec_api(
    request: Request,
    payload: SpecCreateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        spec = create_spec(db, payload.model_dump())
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_spec_to_dict(spec), request_id=get_request_id(request))


@router.get("/specs", summary="List Specs")
def list_specs_api(
    request: Request,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    specs = list_specs(db)
    return success_response(
        data=[_spec_to_dict(item) for item in specs],
        request_id=get_request_id(request),
    )


@router.get("/specs/{spec_id}", summary="Get Spec")
def get_spec_api(
    request: Request,
    spec_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        spec = get_spec(db, spec_id)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data=_spec_to_dict(spec), request_id=get_request_id(request))


@router.put("/specs/{spec_id}", summary="Update Spec")
def update_spec_api(
    request: Request,
    spec_id: int,
    payload: SpecUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        spec = get_spec(db, spec_id)
        updated = update_spec(db, spec, payload.model_dump(exclude_unset=True))
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_spec_to_dict(updated), request_id=get_request_id(request))


@router.patch("/specs/{spec_id}/active", summary="Patch Spec Active")
def patch_spec_active_api(
    request: Request,
    spec_id: int,
    payload: SpecActivePatchRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        spec = patch_spec_active(db, spec_id, payload.is_active)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_spec_to_dict(spec), request_id=get_request_id(request))


@router.delete("/specs/{spec_id}", summary="Delete Spec")
def delete_spec_api(
    request: Request,
    spec_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_spec(db, spec_id)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data={"deleted": True}, request_id=get_request_id(request))


@router.post("/specs/{spec_id}/rules", summary="Create Spec Rule")
def create_spec_rule_api(
    request: Request,
    spec_id: int,
    payload: SpecRuleCreateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rule = create_spec_rule(db, spec_id, payload.model_dump())
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_rule_to_dict(rule), request_id=get_request_id(request))


@router.get("/specs/{spec_id}/rules", summary="List Spec Rules")
def list_spec_rules_api(
    request: Request,
    spec_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rules = list_spec_rules(db, spec_id)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(
        data=[_rule_to_dict(item) for item in rules],
        request_id=get_request_id(request),
    )


@router.get("/spec-rules/{rule_id}", summary="Get Spec Rule")
def get_spec_rule_api(
    request: Request,
    rule_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rule = get_spec_rule(db, rule_id)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data=_rule_to_dict(rule), request_id=get_request_id(request))


@router.put("/spec-rules/{rule_id}", summary="Update Spec Rule")
def update_spec_rule_api(
    request: Request,
    rule_id: int,
    payload: SpecRuleUpdateRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rule = get_spec_rule(db, rule_id)
        updated = update_spec_rule(db, rule, payload.model_dump(exclude_unset=True))
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_rule_to_dict(updated), request_id=get_request_id(request))


@router.patch("/spec-rules/{rule_id}/active", summary="Patch Spec Rule Active")
def patch_spec_rule_active_api(
    request: Request,
    rule_id: int,
    payload: SpecRuleActivePatchRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        updated = patch_spec_rule_active(db, rule_id, payload.is_active)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(data=_rule_to_dict(updated), request_id=get_request_id(request))


@router.delete("/spec-rules/{rule_id}", summary="Delete Spec Rule")
def delete_spec_rule_api(
    request: Request,
    rule_id: int,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        delete_spec_rule(db, rule_id)
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return success_response(data={"deleted": True}, request_id=get_request_id(request))


@router.put("/specs/{spec_id}/rules/reorder", summary="Reorder Spec Rules")
def reorder_spec_rules_api(
    request: Request,
    spec_id: int,
    payload: SpecRuleReorderRequest,
    _admin: CurrentUser = Depends(role_required("ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    try:
        rules = reorder_spec_rules(db, spec_id, [item.model_dump() for item in payload.items])
    except SpecNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpecValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return success_response(
        data=[_rule_to_dict(item) for item in rules],
        request_id=get_request_id(request),
    )
