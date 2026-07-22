"""Frozen DR-001 decision policy using unrounded named metrics."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict

from founderloop.domain.enums import VariantKind, Verdict


class DecisionPolicyResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    org_id: str
    evaluation_id: str
    verdict: Verdict
    selected_variant: VariantKind
    variant_dispositions: dict[str, Verdict]
    rationale: str
    rollout_percentage: int = 0
    approval_required: bool = False
    fallback_variant: VariantKind | None = None
    completion_gain_percentage_points: Decimal
    kill_condition: str = "agent_failure_rate > 0.05"


def _field(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _variant_name(metric: Any) -> str:
    value = _field(metric, "variant")
    return str(getattr(value, "value", value))


def _decimal(metric: Any, name: str) -> Decimal:
    value = _field(metric, name)
    if value is None:
        raise ValueError(f"metric {name} is unavailable")
    return Decimal(str(value))


def evaluate_arena_results(evaluation: Any) -> DecisionPolicyResult:
    """Apply DR-001 by variant name; list order and display fields are ignored."""

    metrics = list(_field(evaluation, "metrics", []))
    by_variant = {_variant_name(metric): metric for metric in metrics}
    if len(metrics) != 3 or set(by_variant) != {"A", "B", "C"}:
        raise ValueError("evaluation must contain exactly one metric row for A, B, and C")
    a_completion = _decimal(by_variant["A"], "task_completion_rate")
    b_completion = _decimal(by_variant["B"], "task_completion_rate")
    c_completion = _decimal(by_variant["C"], "task_completion_rate")
    c_failure = _decimal(by_variant["C"], "agent_failure_rate")
    c_cost = _decimal(by_variant["C"], "cost_per_completed_task_usd")
    gain = (c_completion - a_completion) * Decimal("100")

    dispositions = {"A": Verdict.KILL, "B": Verdict.KILL, "C": Verdict.KILL}
    rollout = 0
    approval_required = False
    fallback: VariantKind | None = None
    if c_failure > Decimal("0.05") and b_completion >= Decimal("0.80"):
        verdict = Verdict.SHIP
        selected = VariantKind.B
        dispositions["B"] = Verdict.SHIP
        rationale = "C exceeds the 5% failure ceiling; viable B is selected."
    elif c_failure <= Decimal("0.05") and c_completion > b_completion and c_cost <= Decimal("0.20"):
        verdict = Verdict.SHIP
        selected = VariantKind.C
        dispositions["C"] = Verdict.SHIP
        rationale = "C improves completion and meets the failure and inclusive cost ceilings."
    elif c_failure <= Decimal("0.05") and c_completion > b_completion and c_cost > Decimal("0.20"):
        verdict = Verdict.ITERATE
        selected = VariantKind.C
        dispositions["B"] = Verdict.SHIP
        dispositions["C"] = Verdict.ITERATE
        rollout = 5
        approval_required = True
        fallback = VariantKind.B
        rationale = "C improves completion safely but exceeds the $0.20 ship ceiling."
    elif b_completion >= Decimal("0.80"):
        verdict = Verdict.SHIP
        selected = VariantKind.B
        dispositions["B"] = Verdict.SHIP
        rationale = "C did not improve completion; viable B is selected."
    else:
        verdict = Verdict.KILL
        selected = VariantKind.A
        rationale = "No variant satisfies the viability and safety policy."

    return DecisionPolicyResult(
        org_id=str(_field(evaluation, "org_id")),
        evaluation_id=str(_field(evaluation, "evaluation_id")),
        verdict=verdict,
        selected_variant=selected,
        variant_dispositions=dispositions,
        rationale=rationale,
        rollout_percentage=rollout,
        approval_required=approval_required,
        fallback_variant=fallback,
        completion_gain_percentage_points=gain,
    )
