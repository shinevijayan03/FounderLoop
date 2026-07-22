from __future__ import annotations

from copy import deepcopy
from decimal import Decimal

import pytest
from pydantic import ValidationError

from tests._contracts import field, symbol, validate, value


def _arena_payload():
    return {
        "arena_id": "f24252b5-d987-46f4-948f-902ddd6f1ac6",
        "org_id": "3f654879-23a8-49f1-889f-f198438e393a",
        "hypothesis_id": "HYP-000047",
        "variants": [
            {
                "kind": "A",
                "mode": "prompt_only",
                "tools": [],
                "approval_required": False,
            },
            {
                "kind": "B",
                "mode": "guided",
                "tools": [],
                "approval_required": True,
                "prefilled_actions": ["demo.create_draft"],
            },
            {
                "kind": "C",
                "mode": "bounded_agent",
                "tools": ["demo.create_draft"],
                "approval_required": True,
                "limits": {"max_steps": 5, "timeout_ms": 5000, "max_cost_usd": "0.50"},
                "fallback_variant": "B",
            },
        ],
    }


def _validate_arena(payload):
    return validate(symbol("founderloop.prototype_arena.models", "ArenaSpec"), payload)


def test_ut_arn_001_golden_arena_has_exactly_a_b_c_in_canonical_order():
    arena = _validate_arena(_arena_payload())
    assert [value(field(item, "kind")) for item in field(arena, "variants")] == ["A", "B", "C"]


@pytest.mark.parametrize(
    "mutation",
    [
        lambda p: p["variants"][0].update(tools=["demo.create_draft"]),
        lambda p: p["variants"][0].update(mode="bounded_agent"),
        lambda p: p["variants"][1].update(tools=["demo.create_draft"]),
        lambda p: p["variants"][1].update(can_invoke=True),
        lambda p: p["variants"][2].pop("approval_required"),
        lambda p: p["variants"][2].pop("limits"),
        lambda p: p["variants"][2].pop("tools"),
        lambda p: p["variants"][2].pop("fallback_variant"),
        lambda p: p["variants"].append(deepcopy(p["variants"][2])),
    ],
)
def test_ut_arn_002_003_004_reject_capability_policy_violations(mutation):
    payload = _arena_payload()
    mutation(payload)
    with pytest.raises(ValidationError):
        _validate_arena(payload)


def test_ut_arn_003_guided_prefill_without_invocation_is_allowed():
    arena = _validate_arena(_arena_payload())
    variant_b = field(arena, "variants")[1]
    assert value(field(variant_b, "mode")) == "guided"
    assert field(variant_b, "tools") == []


def test_ut_evl_001_completion_retains_raw_fraction():
    calculate = symbol("founderloop.evals.metrics", "task_completion_rate")
    result = calculate(completed=23, initiated=30)
    assert field(result, "numerator") == 23
    assert field(result, "denominator") == 30
    assert field(result, "value") == Decimal(23) / Decimal(30)


def test_ut_evl_002_zero_denominator_is_unavailable_not_fabricated_zero():
    calculate = symbol("founderloop.evals.metrics", "task_completion_rate")
    result = calculate(completed=0, initiated=0)
    assert field(result, "value") is None
    assert field(result, "unavailable_reason") == "NO_INITIATED_TASKS"


def test_ut_evl_003_failure_and_cost_expose_numerators_and_denominators():
    failure = symbol("founderloop.evals.metrics", "agent_failure_rate")(failed=1, attempted=25)
    cost = symbol("founderloop.evals.metrics", "cost_per_completed_task")(
        total_cost_usd=Decimal("11.70"), completed=30
    )
    assert field(failure, "value") == Decimal("0.04")
    assert (field(failure, "numerator"), field(failure, "denominator")) == (1, 25)
    assert field(cost, "value") == Decimal("0.39")
    assert field(cost, "numerator") == Decimal("11.70")
    assert field(cost, "denominator") == 30


def _decision(payload):
    evaluation_type = symbol("founderloop.domain.models", "ArenaEvaluationResult")
    evaluate = symbol("founderloop.decision_engine.rules", "evaluate_arena_results")
    return evaluate(validate(evaluation_type, payload))


@pytest.mark.parametrize(
    ("case_id", "overrides", "verdict", "selected", "c_disposition"),
    [
        ("UT-DEC-001", {"c_failure": "0.05", "c_cost": "0.20"}, "SHIP", "C", "SHIP"),
        (
            "UT-DEC-002",
            {"c_failure": "0.0500001", "c_cost": "0.01"},
            "SHIP",
            "B",
            "KILL",
        ),
        (
            "UT-DEC-003",
            {"c_failure": "0.04", "c_cost": "0.200001"},
            "ITERATE",
            "C",
            "ITERATE",
        ),
        (
            "UT-DEC-004",
            {"b_completion": "0.80", "c_completion": "0.80"},
            "SHIP",
            "B",
            "KILL",
        ),
        (
            "UT-DEC-005",
            {"b_completion": "0.799999", "c_completion": "0.79"},
            "KILL",
            "A",
            "KILL",
        ),
        ("UT-DEC-006", {}, "ITERATE", "C", "ITERATE"),
    ],
    ids=lambda item: item if isinstance(item, str) and item.startswith("UT-") else None,
)
def test_dr_001_truth_table_boundaries(
    metrics_payload_factory, case_id, overrides, verdict, selected, c_disposition
):
    decision = _decision(metrics_payload_factory(**overrides))
    assert value(field(decision, "verdict")) == verdict, case_id
    assert value(field(decision, "selected_variant")) == selected, case_id
    dispositions = field(decision, "variant_dispositions")
    assert value(dispositions["C"]) == c_disposition, case_id
    if case_id == "UT-DEC-003":
        assert field(decision, "rollout_percentage") == 5
        assert field(decision, "approval_required") is True
        assert value(field(decision, "fallback_variant")) == "B"
    if case_id == "UT-DEC-005":
        assert all(value(item) == "KILL" for item in dispositions.values())
    if case_id == "UT-DEC-006":
        assert field(decision, "completion_gain_percentage_points") == Decimal("16")


def test_ut_dec_007_metric_order_and_display_rounding_do_not_change_verdict(
    metrics_payload_factory,
):
    payload = metrics_payload_factory(c_completion="0.9000001", c_cost="0.200001")
    reference = _decision(payload)
    shuffled = deepcopy(payload)
    shuffled["metrics"] = list(reversed(shuffled["metrics"]))
    for metric in shuffled["metrics"]:
        metric["display_task_completion_rate"] = "90%"
        metric["display_cost_per_completed_task_usd"] = "$0.20"
    replay = _decision(shuffled)
    assert value(field(reference, "verdict")) == "ITERATE"
    assert value(field(replay, "verdict")) == "ITERATE"
    assert value(field(reference, "selected_variant")) == value(field(replay, "selected_variant"))
