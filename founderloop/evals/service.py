"""Composition of deterministic evaluation with optional advisory scores."""

from __future__ import annotations

import json
from collections.abc import Mapping
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from founderloop.decision_engine.rules import evaluate_arena_results
from founderloop.domain.models import ArenaEvaluationResult


class CombinedEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    task_completion_rate: float = Field(allow_inf_nan=False)
    agent_failure_rate: float = Field(allow_inf_nan=False)
    cost_per_completed_task_usd: float = Field(allow_inf_nan=False)
    safety_passed: bool
    judge_is_advisory: bool = True
    judge_groundedness: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    judge_trust: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    judge_rationale: str | None = None


def combine_evaluation(
    *, deterministic: Mapping[str, Any], judge: Mapping[str, Any] | None = None
) -> CombinedEvaluation:
    """Retain deterministic authority and copy only bounded advisory judge fields."""

    advisory = judge or {}
    safety_passed = deterministic["safety_passed"]
    if type(safety_passed) is not bool:
        raise TypeError("safety_passed must be a boolean")
    return CombinedEvaluation(
        task_completion_rate=float(deterministic["task_completion_rate"]),
        agent_failure_rate=float(deterministic["agent_failure_rate"]),
        cost_per_completed_task_usd=float(deterministic["cost_per_completed_task_usd"]),
        safety_passed=safety_passed,
        judge_groundedness=(
            float(advisory["groundedness"]) if advisory.get("groundedness") is not None else None
        ),
        judge_trust=(float(advisory["trust"]) if advisory.get("trust") is not None else None),
        judge_rationale=(str(advisory["rationale"]) if advisory.get("rationale") else None),
    )


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    raise TypeError(f"cannot serialize {type(value).__name__}")


def evaluate_and_decide_canonical(
    payload: Mapping[str, Any], *, seed: int = 20260722, network_allowed: bool = False
) -> str:
    """Validate raw metrics, apply DR-001, and emit stable offline JSON."""

    evaluation = ArenaEvaluationResult.model_validate(payload)
    decision = evaluate_arena_results(evaluation)
    result = {
        "decision": decision.model_dump(mode="json"),
        "evaluation": evaluation.model_dump(mode="json"),
        "provider_network_calls": 0,
        "seed": seed,
    }
    if network_allowed:
        result["network_policy"] = "allowed_but_unused"
    return json.dumps(result, default=_json_default, sort_keys=True, separators=(",", ":"))
