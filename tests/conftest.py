from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

ORG_ID = "3f654879-23a8-49f1-889f-f198438e393a"
OTHER_ORG_ID = "f1333395-98d5-446d-9614-a3632e6d5576"
SIGNAL_IDS = {
    "telemetry": "018f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
    "user_feedback": "118f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
    "interview_transcript": "218f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
    "ai_trace": "318f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
    "eval_result": "418f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
    "finops_cost": "518f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
}


def _payloads() -> dict[str, dict[str, Any]]:
    return {
        "telemetry": {
            "event_name": "task_completed",
            "metric_name": "task_completion",
            "metric_value": 1,
            "task_outcome": "completed",
        },
        "user_feedback": {
            "feedback_id": "feedback-001",
            "rating": 2,
            "qualitative_text": "I had to switch context to complete the task.",
        },
        "interview_transcript": {
            "interview_id": "interview-001",
            "consent": True,
            "turns": [
                {"speaker": "participant", "start": 0.0, "end": 2.0, "text": "Too many steps."}
            ],
        },
        "ai_trace": {
            "trace_id": "trace-001",
            "span_id": "span-001",
            "operation": "agent.run",
            "status": "ok",
            "latency_ms": 125.0,
            "prompt_tokens": 20,
            "completion_tokens": 10,
            "cost_usd": "0.0100",
        },
        "eval_result": {
            "eval_run_id": "eval-run-001",
            "case_id": "case-001",
            "rubric_version": "arena-v1",
            "scores": {"groundedness": 0.94},
            "deterministic": True,
        },
        "finops_cost": {
            "billing_id": "bill-001",
            "provider": "offline",
            "cost_usd": "0.0100",
            "currency": "USD",
        },
    }


@pytest.fixture
def signal_payload_factory():
    def make(source_type: str = "telemetry", **overrides: Any) -> dict[str, Any]:
        payload = {
            "schema_version": "1.0",
            "signal_id": SIGNAL_IDS[source_type],
            "org_id": ORG_ID,
            "source_type": source_type,
            "source_event_id": f"demo:{source_type}:001",
            "occurred_at": "2026-07-20T10:15:30Z",
            "ingested_at": "2026-07-20T10:15:32Z",
            "session_id": "ses_demo_0042",
            "user_ref": "usr_hmac_84d2",
            "cohort_refs": ["enterprise_trial"],
            "payload": deepcopy(_payloads()[source_type]),
            "provenance": {
                "connector": "demo_loader",
                "source_uri": f"dataset://{source_type}.json",
                "checksum_sha256": "a" * 64,
            },
        }
        payload.update(overrides)
        return payload

    return make


@pytest.fixture
def metrics_payload_factory():
    def make(
        *,
        a_completion: str = "0.76",
        b_completion: str = "0.84",
        c_completion: str = "0.92",
        c_failure: str = "0.04",
        c_cost: str = "0.39",
    ) -> dict[str, Any]:
        common = {"groundedness": "0.94", "sample_size": 30}
        return {
            "evaluation_id": "5e4dc14f-ece5-4969-8024-b78ec78c0339",
            "org_id": ORG_ID,
            "dataset_version": "demo-ai-assistant-v1",
            "rubric_version": "arena-v1",
            "metrics": [
                {
                    "variant": "A",
                    "task_completion_rate": a_completion,
                    "agent_failure_rate": "0",
                    "cost_per_completed_task_usd": "0.08",
                    **common,
                },
                {
                    "variant": "B",
                    "task_completion_rate": b_completion,
                    "agent_failure_rate": "0",
                    "cost_per_completed_task_usd": "0.14",
                    **common,
                },
                {
                    "variant": "C",
                    "task_completion_rate": c_completion,
                    "agent_failure_rate": c_failure,
                    "cost_per_completed_task_usd": c_cost,
                    **common,
                },
            ],
        }

    return make


@pytest.fixture
def decision_draft_factory(metrics_payload_factory):
    def make(sequence: int = 1, *, org_id: str = ORG_ID) -> dict[str, Any]:
        return {
            "org_id": org_id,
            "created_at": f"2026-07-22T10:00:{sequence:02d}Z",
            "evaluation_id": metrics_payload_factory()["evaluation_id"],
            "verdict": "ITERATE",
            "selected_variant": "C",
            "variant_dispositions": {"A": "KILL", "B": "SHIP", "C": "ITERATE"},
            "rationale": "C improves completion but exceeds the $0.20 ship ceiling.",
            "rollout_percentage": 5,
            "approval_required": True,
            "fallback_variant": "B",
            "evidence_references": [SIGNAL_IDS["telemetry"], SIGNAL_IDS["user_feedback"]],
            "kill_condition": "agent_failure_rate > 0.05",
        }

    return make


@pytest.fixture
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FOUNDERLOOP_DATABASE_PATH", str(tmp_path / "founderloop.sqlite3"))
    monkeypatch.setenv("FOUNDERLOOP_LEDGER_PATH", str(tmp_path / "DECISIONS.md"))
    monkeypatch.setenv("FOUNDERLOOP_PACKAGE_ROOT", str(tmp_path / "packages"))
    monkeypatch.setenv("FOUNDERLOOP_PROVIDER_MODE", "deterministic")
    monkeypatch.setenv("FOUNDERLOOP_DEVELOPMENT_ORG_ID", ORG_ID)
    monkeypatch.setenv("FOUNDERLOOP_DEVELOPMENT_ROLE", "operator")
    monkeypatch.setenv("FOUNDERLOOP_DISABLE_NETWORK", "1")

    from fastapi.testclient import TestClient

    from tests._contracts import symbol

    create_app = symbol("apps.api.main", "create_app")
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture
def org_uuid() -> UUID:
    return UUID(ORG_ID)
