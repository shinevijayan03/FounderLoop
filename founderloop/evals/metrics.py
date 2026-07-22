"""Raw, unrounded deterministic evaluation metrics."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, model_validator


class MetricResult(BaseModel):
    """A fraction with enough raw data to audit its derivation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    numerator: int | Decimal
    denominator: int
    value: Decimal | None
    unavailable_reason: str | None = None

    @model_validator(mode="after")
    def validate_raw_fraction(self) -> MetricResult:
        numerator = Decimal(self.numerator)
        if not numerator.is_finite() or numerator < 0:
            raise ValueError("metric numerator must be finite and non-negative")
        if self.denominator < 0:
            raise ValueError("metric denominator cannot be negative")
        if self.denominator == 0:
            if self.value is not None or not self.unavailable_reason:
                raise ValueError("zero-denominator metrics must be unavailable with a reason")
            return self
        if self.value is None or self.unavailable_reason is not None:
            raise ValueError("available metrics require a value and no unavailable reason")
        if not self.value.is_finite():
            raise ValueError("metric value must be finite")
        expected = numerator / Decimal(self.denominator)
        if self.value != expected:
            raise ValueError("metric value must equal numerator divided by denominator")
        return self


def _count_fraction(*, numerator: int, denominator: int, unavailable_reason: str) -> MetricResult:
    if type(numerator) is not int or type(denominator) is not int:
        raise TypeError("metric counts must be integers")
    if numerator < 0 or denominator < 0:
        raise ValueError("metric counts cannot be negative")
    if numerator > denominator:
        raise ValueError("metric numerator cannot exceed denominator")
    if denominator == 0:
        return MetricResult(
            numerator=numerator,
            denominator=denominator,
            value=None,
            unavailable_reason=unavailable_reason,
        )
    return MetricResult(
        numerator=numerator,
        denominator=denominator,
        value=Decimal(numerator) / Decimal(denominator),
    )


def task_completion_rate(*, completed: int, initiated: int) -> MetricResult:
    return _count_fraction(
        numerator=completed,
        denominator=initiated,
        unavailable_reason="NO_INITIATED_TASKS",
    )


def agent_failure_rate(*, failed: int, attempted: int) -> MetricResult:
    return _count_fraction(
        numerator=failed,
        denominator=attempted,
        unavailable_reason="NO_ATTEMPTED_AGENT_TASKS",
    )


def cost_per_completed_task(*, total_cost_usd: Decimal, completed: int) -> MetricResult:
    cost = Decimal(total_cost_usd)
    if type(completed) is not int:
        raise TypeError("completed count must be an integer")
    if not cost.is_finite():
        raise ValueError("cost must be finite")
    if cost < 0 or completed < 0:
        raise ValueError("cost and completed count cannot be negative")
    if completed == 0:
        return MetricResult(
            numerator=cost,
            denominator=completed,
            value=None,
            unavailable_reason="NO_COMPLETED_TASKS",
        )
    return MetricResult(
        numerator=cost,
        denominator=completed,
        value=cost / Decimal(completed),
    )
