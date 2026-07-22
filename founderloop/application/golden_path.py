"""Deterministic end-to-end orchestration for the bundled synthetic demo."""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import UUID

from founderloop.adapters.sqlite.decision_repository import SQLiteDecisionRepository
from founderloop.adapters.sqlite.signal_repository import SQLiteSignalRepository
from founderloop.application.dataset import load_demo_dataset
from founderloop.decision_engine.rules import evaluate_arena_results
from founderloop.domain.models import (
    ArenaEvaluationResult,
    DecisionDraft,
    ProductSignal,
    UserFeedbackPayload,
)
from founderloop.evidence_graph.builder import EvidenceGraphBuilder
from founderloop.execution.package_builder import BuildExecutionPackage
from founderloop.hypothesis.generator import DeterministicHypothesisGenerator
from founderloop.prototype_arena.models import ArenaSpec
from founderloop.telemetry.flight_recorder import FlightRecorder


@dataclass(frozen=True, slots=True)
class GoldenPathResult:
    metrics: dict[str, Any]
    ingested_signal_ids: list[UUID]
    hypothesis_evidence_signal_ids: list[UUID]
    hypothesis: Any
    arena: ArenaSpec
    decision: Any
    execution_package: Any
    flight_events: list[Any]
    provider_network_calls: int
    external_mutations: list[str]
    ledger_chain_verified: bool
    ledger_record_count: int
    canonical_result: str


def execute_golden_path(
    *,
    dataset_dir: str | Path,
    state_dir: str | Path,
    seed: int,
    starting_decision_sequence: int,
    network_allowed: bool,
) -> GoldenPathResult:
    """Execute ingest through package creation without any external side effect."""

    if network_allowed:
        raise ValueError("the bundled golden path is offline-only")
    dataset = load_demo_dataset(dataset_dir)
    if seed != int(dataset.manifest["seed"]):
        raise ValueError("seed does not match the versioned demo manifest")

    state_root = Path(state_dir).resolve()
    state_root.mkdir(parents=True, exist_ok=True)
    database_path = state_root / "founderloop.sqlite3"
    signal_repository = SQLiteSignalRepository(database_path)
    signal_repository.initialize()
    recorder = FlightRecorder()
    correlation_id = f"golden-path-{seed}"

    signals = [ProductSignal.model_validate(record) for record in dataset.signal_records]
    stored_signals: list[ProductSignal] = []
    for signal in signals:
        stored, _created = signal_repository.add(signal)
        stored_signals.append(stored)
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="signals.ingested",
        occurred_at="2026-07-22T10:00:00Z",
        safe_message=f"accepted {len(stored_signals)} synthetic demo signals",
        run_id=correlation_id,
        state="complete",
    )

    # Investigation is a deterministic projection of the canonical repository input.
    projection = EvidenceGraphBuilder().project(stored_signals)
    if not projection.snapshot_hash:
        raise RuntimeError("golden investigation did not produce a projection")
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="investigation.projected",
        occurred_at="2026-07-22T10:00:01Z",
        safe_message="deterministic evidence projection completed",
        run_id=correlation_id,
        state="complete",
    )

    feedback_evidence: list[tuple[ProductSignal, str]] = []
    for signal in stored_signals:
        payload = signal.payload
        if (
            isinstance(payload, UserFeedbackPayload)
            and "switching context" in payload.qualitative_text.lower()
        ):
            feedback_evidence.append((signal, payload.qualitative_text))
    if len(feedback_evidence) != 13:
        raise ValueError("golden feedback fixture must contain 13 context-switch observations")
    evidence_payload = [
        {
            "signal_id": str(signal.signal_id),
            "org_id": str(signal.org_id),
            "relation": "SUPPORTS",
            "excerpt": text,
        }
        for signal, text in feedback_evidence
    ]
    hypothesis = DeterministicHypothesisGenerator(
        template_version="hypothesis-v1", seed=seed
    ).generate(
        evidence=evidence_payload,
        target_metric={
            "name": "task_completion_rate",
            "baseline": "0.76",
            "target": "0.90",
            "window": "7d",
        },
    )
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="hypothesis.generated",
        occurred_at="2026-07-22T10:00:02Z",
        safe_message="evidence-bound hypothesis generated",
        run_id=correlation_id,
        state="complete",
    )

    arena = ArenaSpec.model_validate(
        {
            "arena_id": "f24252b5-d987-46f4-948f-902ddd6f1ac6",
            "org_id": dataset.manifest["organization_id"],
            "hypothesis_id": hypothesis.hypothesis_id,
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
                    "limits": {
                        "max_steps": 5,
                        "timeout_ms": 5000,
                        "max_cost_usd": "0.50",
                    },
                    "fallback_variant": "B",
                },
            ],
        }
    )
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="arena.created",
        occurred_at="2026-07-22T10:00:03Z",
        safe_message="canonical A B C arena created",
        run_id=correlation_id,
        state="complete",
    )

    declared = dataset.records_by_file["eval_results.json"]
    if len(declared) != 90:
        raise ValueError("golden evaluation fixture must contain 90 case outcomes")
    arena_metrics = _compute_arena_metrics(declared)
    expected_arena = dataset.manifest["arena_baseline"]
    if (
        arena_metrics["completion_rates"] != expected_arena["completion_rates"]
        or arena_metrics["cost_per_completed_task_usd"]
        != expected_arena["cost_per_completed_task_usd"]
        or arena_metrics["c_agent_failure_rate"] != expected_arena["c_agent_failure_rate"]
        or arena_metrics["a_to_c_gain_percentage_points"]
        != expected_arena["a_to_c_gain_percentage_points"]
    ):
        raise ValueError("evaluation records do not reproduce the golden manifest baselines")
    completion = arena_metrics["completion_rates"]
    costs = arena_metrics["cost_per_completed_task_usd"]
    evaluation = ArenaEvaluationResult.model_validate(
        {
            "evaluation_id": "5e4dc14f-ece5-4969-8024-b78ec78c0339",
            "org_id": dataset.manifest["organization_id"],
            "dataset_version": dataset.manifest["dataset_version"],
            "rubric_version": "arena-v1",
            "metrics": [
                {
                    "variant": variant,
                    "task_completion_rate": completion[variant],
                    "agent_failure_rate": (
                        arena_metrics["c_agent_failure_rate"] if variant == "C" else "0"
                    ),
                    "cost_per_completed_task_usd": costs[variant],
                    "groundedness": "0.94",
                    "sample_size": 30,
                }
                for variant in ("A", "B", "C")
            ],
        }
    )
    policy = evaluate_arena_results(evaluation)
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="evaluation.completed",
        occurred_at="2026-07-22T10:00:04Z",
        safe_message="offline deterministic evaluation completed",
        run_id=correlation_id,
        state="complete",
    )

    evidence_ids = [UUID(str(item.signal_id)) for item in hypothesis.root_cause_evidence]
    decision_draft = DecisionDraft.model_validate(
        {
            "org_id": policy.org_id,
            "created_at": "2026-07-22T10:00:00Z",
            "evaluation_id": policy.evaluation_id,
            "verdict": policy.verdict.value,
            "selected_variant": policy.selected_variant.value,
            "variant_dispositions": {
                variant: disposition.value
                for variant, disposition in policy.variant_dispositions.items()
            },
            "rationale": policy.rationale,
            "rollout_percentage": policy.rollout_percentage or 0,
            "approval_required": policy.approval_required,
            "fallback_variant": (
                policy.fallback_variant.value if policy.fallback_variant is not None else None
            ),
            "evidence_references": evidence_ids,
            "kill_condition": policy.kill_condition,
        }
    )
    decision_repository = SQLiteDecisionRepository(
        database_path=database_path,
        projection_path=state_root / "DECISIONS.md",
        starting_decision_sequence=starting_decision_sequence,
    )
    decision_repository.initialize()
    decision = decision_repository.append(
        decision_draft,
        idempotency_key=f"golden-path-{seed}-decision-{starting_decision_sequence}",
    )
    verification = decision_repository.verify_chain(decision_draft.org_id)
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="decision.recorded",
        occurred_at="2026-07-22T10:00:05Z",
        safe_message="immutable decision recorded and chain verified",
        run_id=correlation_id,
        state="complete",
    )

    execution_package = BuildExecutionPackage(package_root=state_root / "packages").build(
        decision=decision,
        requested_artifacts=[
            {"kind": "prd", "filename": "PRD.md"},
            {"kind": "acceptance_criteria", "filename": "ACCEPTANCE_CRITERIA.md"},
            {"kind": "issue_draft", "filename": "ISSUE_DRAFT.md"},
            {"kind": "rollout", "filename": "ROLLOUT.json"},
        ],
    )
    recorder.record(
        org_id=dataset.manifest["organization_id"],
        correlation_id=correlation_id,
        stage="execution.package_built",
        occurred_at="2026-07-22T10:00:06Z",
        safe_message="local execution package created without external mutation",
        run_id=correlation_id,
        state="complete",
    )
    flight_events = recorder.list_events(
        org_id=dataset.manifest["organization_id"], correlation_id=correlation_id
    )

    manifest_changes = dataset.manifest["declared_changes"]
    telemetry_changes = _compute_telemetry_changes(
        dataset.records_by_file["telemetry_events.json"], manifest_changes
    )
    expected_changes = {name: Decimal(change["value"]) for name, change in manifest_changes.items()}
    if telemetry_changes != expected_changes:
        raise ValueError("telemetry records do not reproduce the golden manifest changes")
    metrics: dict[str, Any] = telemetry_changes
    metrics.update(
        {
            "context_switching_negative_feedback_share": Decimal(13) / Decimal(21),
            "completion_rates": {variant: Decimal(value) for variant, value in completion.items()},
            "a_to_c_gain_percentage_points": Decimal(
                arena_metrics["a_to_c_gain_percentage_points"]
            ),
        }
    )
    ingested_ids = sorted((signal.signal_id for signal in stored_signals), key=str)
    hypothesis_ids = [item.signal_id for item in hypothesis.root_cause_evidence]
    canonical_result = json.dumps(
        {
            "dataset_version": dataset.manifest["dataset_version"],
            "seed": seed,
            "metrics": metrics,
            "ingested_signal_ids": ingested_ids,
            "hypothesis_evidence_signal_ids": hypothesis_ids,
            "decision": decision.model_dump(mode="json"),
            "execution_package_id": str(execution_package.package_id),
            "provider_network_calls": 0,
            "external_mutations": [],
        },
        default=_json_default,
        sort_keys=True,
        separators=(",", ":"),
    )
    return GoldenPathResult(
        metrics=metrics,
        ingested_signal_ids=ingested_ids,
        hypothesis_evidence_signal_ids=hypothesis_ids,
        hypothesis=hypothesis,
        arena=arena,
        decision=decision,
        execution_package=execution_package,
        flight_events=flight_events,
        provider_network_calls=0,
        external_mutations=[],
        ledger_chain_verified=verification.valid,
        ledger_record_count=verification.record_count,
        canonical_result=canonical_result,
    )


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, UUID):
        return str(value)
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    raise TypeError(f"cannot serialize {type(value).__name__}")


def _compute_arena_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    grouped = {
        variant: [row for row in records if row.get("variant") == variant] for variant in "ABC"
    }
    if any(len(rows) != 30 for rows in grouped.values()):
        raise ValueError("evaluation fixture must contain 30 cases for each variant")

    def average(variant: str, field: str) -> Decimal:
        values = [Decimal(str(row[field])) for row in grouped[variant]]
        return sum(values, Decimal(0)) / Decimal(len(values))

    completion = {variant: average(variant, "task_completion_rate") for variant in "ABC"}
    costs = {variant: average(variant, "cost_per_completed_task_usd") for variant in "ABC"}
    failure = average("C", "agent_failure_rate")
    return {
        "completion_rates": {variant: str(value) for variant, value in completion.items()},
        "cost_per_completed_task_usd": {variant: str(value) for variant, value in costs.items()},
        "c_agent_failure_rate": str(failure),
        "a_to_c_gain_percentage_points": str(
            ((completion["C"] - completion["A"]) * Decimal(100)).normalize()
        ),
    }


def _compute_telemetry_changes(
    records: list[dict[str, Any]], declared: dict[str, dict[str, str]]
) -> dict[str, Decimal]:
    snapshots = {
        str(record.get("payload", {}).get("metric_name")): record.get("payload", {})
        for record in records
        if record.get("payload", {}).get("event_name") == "metric_snapshot"
    }
    result: dict[str, Decimal] = {}
    for output_name, contract in declared.items():
        metric_name = output_name.removesuffix("_change")
        payload = snapshots.get(metric_name)
        if payload is None:
            raise ValueError(f"telemetry snapshot is missing: {metric_name}")
        current = Decimal(str(payload["metric_value"]))
        baseline = Decimal(str(payload["baseline"]))
        method = contract["method"]
        if method == "relative":
            if baseline == 0:
                raise ValueError(f"relative telemetry baseline is zero: {metric_name}")
            result[output_name] = (current - baseline) / baseline
        elif method == "point":
            result[output_name] = current - baseline
        else:
            raise ValueError(f"unsupported telemetry change method: {method}")
    return result
