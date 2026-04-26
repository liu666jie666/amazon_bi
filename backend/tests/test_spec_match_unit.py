from types import SimpleNamespace

from app.models.spec import SpecRule
from app.services.import_service import _is_rule_matched
from app.services.import_service import _match_spec_id_for_row


def _rule(
    *,
    spec_id: int,
    rule_type: str,
    pattern_text: str,
    ignore_case: int = 1,
    priority: int = 1,
) -> SpecRule:
    return SpecRule(
        spec_id=spec_id,
        rule_type=rule_type,
        pattern_text=pattern_text,
        ignore_case=ignore_case,
        priority=priority,
        is_active=1,
    )


def test_is_rule_matched_exact_prefix_regex() -> None:
    exact = _rule(spec_id=1, rule_type="EXACT", pattern_text="MODEL-16x20", ignore_case=1)
    prefix = _rule(spec_id=2, rule_type="PREFIX", pattern_text="SPECIAL", ignore_case=1)
    regex = _rule(spec_id=3, rule_type="REGEX", pattern_text=r"SKU-\d{2}", ignore_case=0)

    assert _is_rule_matched(exact, "model-16x20")
    assert _is_rule_matched(prefix, "special-poster")
    assert _is_rule_matched(regex, "SKU-12")
    assert not _is_rule_matched(regex, "sku-12")


def test_match_spec_id_priority_models_then_title_then_sku() -> None:
    rules = [
        _rule(spec_id=10, rule_type="EXACT", pattern_text="MODEL-A", priority=1),
        _rule(spec_id=20, rule_type="PREFIX", pattern_text="TITLE-B", priority=2),
        _rule(spec_id=30, rule_type="EXACT", pattern_text="SKU-C", priority=3),
    ]
    row = SimpleNamespace(models="MODEL-A", title="TITLE-B-001", sku="SKU-C")
    assert _match_spec_id_for_row(rules, row) == 10

    row2 = SimpleNamespace(models=None, title="TITLE-B-001", sku="SKU-C")
    assert _match_spec_id_for_row(rules, row2) == 20

    row3 = SimpleNamespace(models=None, title=None, sku="SKU-C")
    assert _match_spec_id_for_row(rules, row3) == 30
