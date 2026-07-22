from __future__ import annotations

import json

import pytest

from tests._contracts import symbol


@pytest.mark.deterministic
def test_deterministic_provider_outputs_are_byte_equivalent_across_ten_runs(
    signal_payload_factory,
):
    provider_type = symbol(
        "founderloop.adapters.providers.deterministic", "DeterministicStructuredProvider"
    )
    request_type = symbol("founderloop.ports.models", "StructuredRequest")
    provider = provider_type(seed=20260722)
    request = request_type(
        operation="generate_hypothesis_and_arena",
        template_version="golden-v1",
        payload={
            "signals": [
                signal_payload_factory("telemetry"),
                signal_payload_factory("user_feedback"),
            ],
            "target_metric": "task_completion_rate",
        },
    )

    outputs = [provider.generate(request).canonical_json for _ in range(10)]

    assert len(set(outputs)) == 1
    decoded = json.loads(outputs[0])
    assert [variant["kind"] for variant in decoded["arena"]["variants"]] == ["A", "B", "C"]


@pytest.mark.deterministic
def test_metric_and_decision_pipeline_is_repeatable_for_identical_raw_inputs(
    metrics_payload_factory,
):
    evaluate = symbol("founderloop.evals.service", "evaluate_and_decide_canonical")
    payload = metrics_payload_factory()

    outputs = [evaluate(payload, seed=20260722, network_allowed=False) for _ in range(10)]

    assert len(set(outputs)) == 1
    decoded = json.loads(outputs[0])
    assert decoded["decision"]["verdict"] == "ITERATE"
    assert decoded["decision"]["selected_variant"] == "C"
    assert decoded["decision"]["rollout_percentage"] == 5
    assert decoded["provider_network_calls"] == 0
