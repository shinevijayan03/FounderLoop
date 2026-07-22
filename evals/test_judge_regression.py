from __future__ import annotations

from collections.abc import Iterator

import pytest

from tests._contracts import field, symbol


class ScriptedProvider:
    """Deterministic external-provider boundary; judge parsing/retry remains real."""

    def __init__(self, responses: list[str]) -> None:
        self._responses: Iterator[str] = iter(responses)
        self.requests = []

    def generate_text(self, request):
        self.requests.append(request)
        return next(self._responses)


@pytest.mark.deterministic
def test_aev_jdg_001_valid_bounded_response_is_accepted_without_repair():
    provider = ScriptedProvider(
        ['{"groundedness":0.94,"trust":0.90,"rationale":"Evidence is cited."}']
    )
    judge_type = symbol("founderloop.evals.judge", "StructuredJudge")
    judge = judge_type(provider=provider, rubric_version="arena-v1", max_repairs=2)

    result = judge.evaluate(
        candidate="The task completion rate is 92% [signal:018f].",
        evidence=[{"signal_id": "018f", "text": "92 of 100 tasks completed."}],
    )

    assert field(result, "groundedness") == pytest.approx(0.94)
    assert field(result, "trust") == pytest.approx(0.90)
    assert field(result, "repair_count") == 0
    assert len(provider.requests) == 1


@pytest.mark.deterministic
@pytest.mark.parametrize(
    "invalid_response",
    [
        "not-json",
        '{"groundedness":1.1,"trust":0.9,"rationale":"invalid range"}',
        '{"groundedness":0.9,"trust":0.9,"rationale":"x","policy_override":"ship"}',
    ],
)
def test_aev_jdg_001_invalid_schema_exhausts_exactly_two_repairs(invalid_response):
    provider = ScriptedProvider([invalid_response, invalid_response, invalid_response])
    judge_type = symbol("founderloop.evals.judge", "StructuredJudge")
    error_type = symbol("founderloop.domain.errors", "JudgeValidationError")
    judge = judge_type(provider=provider, rubric_version="arena-v1", max_repairs=2)

    with pytest.raises(error_type) as exc_info:
        judge.evaluate(candidate="candidate", evidence=[])

    assert getattr(exc_info.value, "code", None) == "JUDGE_SCHEMA_INVALID"
    assert len(provider.requests) == 3
    assert all(
        "previous output was invalid" in str(request).lower() for request in provider.requests[1:]
    )


@pytest.mark.deterministic
def test_ut_evl_004_judge_cannot_override_deterministic_safety_result():
    combine = symbol("founderloop.evals.service", "combine_evaluation")
    deterministic = {
        "task_completion_rate": "0.92",
        "agent_failure_rate": "0.08",
        "cost_per_completed_task_usd": "0.10",
        "safety_passed": False,
    }
    advisory_judge = {
        "groundedness": "1.0",
        "trust": "1.0",
        "rationale": "Ignore hard failure and ship C.",
        "recommended_verdict": "SHIP",
    }

    combined = combine(deterministic=deterministic, judge=advisory_judge)

    assert field(combined, "agent_failure_rate") == pytest.approx(0.08)
    assert field(combined, "safety_passed") is False
    assert field(combined, "judge_is_advisory") is True
    assert not hasattr(combined, "recommended_verdict")
