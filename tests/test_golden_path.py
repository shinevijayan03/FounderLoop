from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from tests._contracts import field, symbol, value


@pytest.mark.integration
@pytest.mark.deterministic
def test_offline_golden_path_dec_000047_is_fully_traceable_and_idempotent(tmp_path):
    run_golden_path = symbol("founderloop.demo", "run_golden_path")
    dataset_dir = Path(__file__).resolve().parents[1] / "datasets" / "demo_ai_assistant"
    state_dir = tmp_path / "state"

    first = run_golden_path(
        dataset_dir=dataset_dir,
        state_dir=state_dir,
        seed=20260722,
        starting_decision_sequence=47,
        network_allowed=False,
    )
    replay = run_golden_path(
        dataset_dir=dataset_dir,
        state_dir=state_dir,
        seed=20260722,
        starting_decision_sequence=47,
        network_allowed=False,
    )

    metrics = field(first, "metrics")
    assert metrics["activation_change"] == Decimal("0.31")
    assert metrics["wau_change"] == Decimal("0.18")
    assert metrics["w4_retention_change"] == Decimal("-0.12")
    assert metrics["satisfaction_change"] == Decimal("-0.08")
    assert metrics["cost_change"] == Decimal("0.37")
    assert metrics["context_switching_negative_feedback_share"] == Decimal(13) / Decimal(21)
    assert metrics["completion_rates"] == {
        "A": Decimal("0.76"),
        "B": Decimal("0.84"),
        "C": Decimal("0.92"),
    }
    assert metrics["a_to_c_gain_percentage_points"] == Decimal("16")

    decision = field(first, "decision")
    assert field(decision, "decision_id") == "DEC-000047"
    assert value(field(decision, "verdict")) == "ITERATE"
    assert value(field(decision, "selected_variant")) == "C"
    assert field(decision, "rollout_percentage") == 5
    assert field(decision, "approval_required") is True
    assert value(field(decision, "fallback_variant")) == "B"
    assert field(first, "provider_network_calls") == 0
    assert field(first, "external_mutations") == []

    source_ids = set(field(first, "ingested_signal_ids"))
    evidence_ids = set(field(first, "hypothesis_evidence_signal_ids"))
    decision_evidence = set(field(decision, "evidence_references"))
    assert evidence_ids
    assert evidence_ids <= source_ids
    assert decision_evidence <= evidence_ids

    package = field(first, "execution_package")
    assert field(package, "decision_id") == "DEC-000047"
    assert all(Path(field(item, "path")).is_file() for item in field(package, "artifacts"))
    assert field(first, "ledger_chain_verified") is True
    assert field(first, "canonical_result") == field(replay, "canonical_result")
    assert field(replay, "decision").decision_id == "DEC-000047"
    assert field(replay, "ledger_record_count") == 1
