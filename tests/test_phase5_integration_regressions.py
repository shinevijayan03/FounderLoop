from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api.main import MAX_REQUEST_BYTES, create_app
from founderloop.application.dataset import load_demo_dataset
from founderloop.application.golden_path import (
    _compute_arena_metrics,
    _compute_telemetry_changes,
)
from founderloop.application.idempotency import IdempotencyRegistry
from founderloop.application.ledger_reader import list_ledger_decisions
from founderloop.application.workflow_jobs import WorkflowJobRegistry
from founderloop.domain.models import DecisionDraft
from tests.conftest import ORG_ID, OTHER_ORG_ID


def _configure_api(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, role: str = "operator"
) -> None:
    monkeypatch.setenv("FOUNDERLOOP_DATABASE_PATH", str(tmp_path / "founderloop.sqlite3"))
    monkeypatch.setenv("FOUNDERLOOP_LEDGER_PATH", str(tmp_path / "DECISIONS.md"))
    monkeypatch.setenv("FOUNDERLOOP_DEVELOPMENT_ORG_ID", ORG_ID)
    monkeypatch.setenv("FOUNDERLOOP_DEVELOPMENT_ROLE", role)
    monkeypatch.setenv("FOUNDERLOOP_PROVIDER_MODE", "deterministic")
    monkeypatch.setenv("FOUNDERLOOP_DISABLE_NETWORK", "1")


def test_atomic_idempotency_claim_rejects_concurrent_changed_body(tmp_path: Path) -> None:
    registry = IdempotencyRegistry(tmp_path / "idempotency.sqlite3")
    registry.initialize()

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = set(
            executor.map(
                lambda body: registry.claim(
                    org_id=ORG_ID,
                    route="POST /api/v1/signals",
                    key="atomic-key-001",
                    body=body,
                ),
                ({"value": 1}, {"value": 2}),
            )
        )

    assert outcomes == {"absent", "conflict"}


def test_workflow_idempotency_survives_application_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure_api(monkeypatch, tmp_path)
    headers = {"Idempotency-Key": "workflow-key-001"}
    with TestClient(create_app()) as client:
        first = client.post("/api/v1/investigations", json={"window": "7d"}, headers=headers)
    with TestClient(create_app()) as restarted_client:
        replay = restarted_client.post(
            "/api/v1/investigations", json={"window": "7d"}, headers=headers
        )
        conflict = restarted_client.post(
            "/api/v1/investigations", json={"window": "14d"}, headers=headers
        )

    assert first.status_code == replay.status_code == 202
    assert first.json()["job_id"] == replay.json()["job_id"]
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "IDEMPOTENCY_KEY_REUSED"


def test_batch_preflight_and_per_item_outcomes_are_non_partial(
    api_client: TestClient, signal_payload_factory
) -> None:
    payload = signal_payload_factory()
    too_many = api_client.post("/api/v1/signals/batch", json={"signals": [payload] * 101})
    too_large = api_client.post(
        "/api/v1/signals/batch",
        content=b" " * (MAX_REQUEST_BYTES + 1),
        headers={"Content-Type": "application/json"},
    )
    invalid = signal_payload_factory(untrusted_extra="rejected")
    mixed = api_client.post(
        "/api/v1/signals/batch",
        json={"signals": [payload, invalid]},
        headers={"Idempotency-Key": "batch-key-0001"},
    )

    assert too_many.status_code == 413
    assert too_many.json()["code"] == "BATCH_LIMIT_EXCEEDED"
    assert too_large.status_code == 413
    assert too_large.json()["code"] == "REQUEST_SIZE_EXCEEDED"
    assert mixed.status_code == 207
    assert [item["status"] for item in mixed.json()["items"]] == [201, 422]
    assert api_client.get("/api/v1/signals").json()["total"] == 1


def test_development_principal_rejects_foreign_org_signal(
    api_client: TestClient, signal_payload_factory
) -> None:
    response = api_client.post(
        "/api/v1/signals",
        json=signal_payload_factory(org_id=OTHER_ORG_ID),
        headers={"Idempotency-Key": "foreign-org-key-001"},
    )

    assert response.status_code == 403
    assert response.json()["code"] == "TENANT_SCOPE_VIOLATION"
    assert api_client.get("/api/v1/signals").json()["total"] == 0


def test_viewer_role_cannot_start_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_payload_factory
) -> None:
    _configure_api(monkeypatch, tmp_path, role="viewer")
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/signals",
            json=signal_payload_factory(),
            headers={"Idempotency-Key": "viewer-key-0001"},
        )

    assert response.status_code == 403
    assert response.json()["code"] == "ROLE_FORBIDDEN"


def test_demo_snapshot_is_complete_for_live_ui(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/demo/golden-path")
    snapshot = response.json()

    assert response.status_code == 200
    assert len(snapshot["metrics"]) >= 3
    assert snapshot["graph"]["nodes"]
    assert snapshot["graph"]["edges"]
    assert len(snapshot["recorder"]["events"]) == 7
    assert snapshot["decisions"][0]["id"] == "DEC-000047"
    assert snapshot["metadata"]["source"] == "deterministic_fixture"
    assert api_client.get("/api/v1/decisions").json() == {"items": [], "total": 0}


def test_sec_dat_001_api_redacts_all_text_bearing_signal_payloads(
    api_client: TestClient, signal_payload_factory
) -> None:
    feedback = signal_payload_factory("user_feedback", user_ref="alice@example.com")
    feedback["payload"]["qualitative_text"] = (
        "Contact alice@example.com with Bearer secret-token-value-1234567890"
    )
    transcript = signal_payload_factory("interview_transcript")
    transcript["payload"]["turns"][0]["text"] = (
        "Call +1 (415) 555-2671 using api_abcdefghijklmnopqrstuvwxyz"
    )
    evaluation = signal_payload_factory("eval_result")
    evaluation["payload"]["scores"] = {"alice@example.com": 0.9}

    first = api_client.post(
        "/api/v1/signals",
        json=feedback,
        headers={"Idempotency-Key": "redaction-feedback-001"},
    )
    second = api_client.post(
        "/api/v1/signals",
        json=transcript,
        headers={"Idempotency-Key": "redaction-transcript-001"},
    )
    third = api_client.post(
        "/api/v1/signals",
        json=evaluation,
        headers={"Idempotency-Key": "redaction-evaluation-001"},
    )
    serialized = json.dumps(api_client.get("/api/v1/signals").json())

    assert first.status_code == second.status_code == third.status_code == 201
    for raw_value in (
        "alice@example.com",
        "secret-token-value-1234567890",
        "+1 (415) 555-2671",
        "api_abcdefghijklmnopqrstuvwxyz",
    ):
        assert raw_value not in serialized
    assert "[REDACTED:email]" in serialized
    assert "[REDACTED:bearer_token]" in serialized
    assert "[REDACTED:phone]" in serialized
    assert "[REDACTED:api_key]" in serialized


def test_request_limit_applies_before_non_batch_model_parsing(api_client: TestClient) -> None:
    response = api_client.post(
        "/api/v1/investigations",
        content=b"x" * (MAX_REQUEST_BYTES + 1),
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": "oversize-request-001",
        },
    )

    assert response.status_code == 413
    assert response.json()["code"] == "REQUEST_SIZE_EXCEEDED"


def test_transcript_aggregate_cardinality_is_bounded(
    api_client: TestClient, signal_payload_factory
):
    transcript = signal_payload_factory("interview_transcript")
    transcript["payload"]["turns"] = [
        {"speaker": "participant", "start": float(index), "end": float(index), "text": "x"}
        for index in range(501)
    ]

    response = api_client.post(
        "/api/v1/signals",
        json=transcript,
        headers={"Idempotency-Key": "oversize-transcript-001"},
    )

    assert response.status_code == 422


def test_application_sqlite_reads_release_all_database_handles(
    tmp_path: Path, decision_draft_factory
) -> None:
    idempotency_path = tmp_path / "idempotency.sqlite3"
    idempotency = IdempotencyRegistry(idempotency_path)
    idempotency.initialize()
    idempotency.claim(org_id=ORG_ID, route="POST /signals", key="release-key", body={})
    os.replace(idempotency_path, tmp_path / "idempotency-moved.sqlite3")

    jobs_path = tmp_path / "jobs.sqlite3"
    jobs = WorkflowJobRegistry(jobs_path)
    jobs.initialize()
    jobs.create_or_replay(
        org_id=ORG_ID, kind="investigation", idempotency_key="release-key", body={}
    )
    jobs.list(org_id=ORG_ID, kind="investigation")
    os.replace(jobs_path, tmp_path / "jobs-moved.sqlite3")

    from founderloop.adapters.sqlite.decision_repository import SQLiteDecisionRepository

    ledger_path = tmp_path / "ledger.sqlite3"
    repository = SQLiteDecisionRepository(
        database_path=ledger_path, projection_path=tmp_path / "DECISIONS.md"
    )
    repository.initialize()
    repository.append(
        DecisionDraft.model_validate(decision_draft_factory()), idempotency_key="release-key"
    )
    list_ledger_decisions(repository, org_id=ORG_ID)
    os.replace(ledger_path, tmp_path / "ledger-moved.sqlite3")


def test_decision_read_fails_closed_after_projection_tamper(
    api_client: TestClient, decision_draft_factory
) -> None:
    repository = api_client.app.state.decision_repository
    repository.append(
        DecisionDraft.model_validate(decision_draft_factory()), idempotency_key="tamper-key"
    )
    assert api_client.get("/api/v1/decisions").status_code == 200
    repository.projection_path.write_text("tampered", encoding="utf-8")

    response = api_client.get("/api/v1/decisions")

    assert response.status_code == 503
    assert response.json()["code"] == "LEDGER_INTEGRITY_FAILURE"


def test_ops_004_second_api_process_refuses_writer_lock_then_lock_releases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure_api(monkeypatch, tmp_path)
    script = """
from fastapi.testclient import TestClient
from apps.api.main import create_app
with TestClient(create_app()) as client:
    print(client.get('/health/ready').status_code)
"""
    with TestClient(create_app()) as first_client:
        assert first_client.get("/health/ready").status_code == 200
        blocked = subprocess.run(
            [sys.executable, "-c", script],
            cwd=Path(__file__).resolve().parents[1],
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

    assert blocked.returncode != 0
    assert "writer lock is already held" in (blocked.stdout + blocked.stderr)
    with TestClient(create_app()) as restarted:
        assert restarted.get("/health/ready").status_code == 200


def test_dataset_metrics_are_recomputed_and_semantic_cost_tamper_fails(
    tmp_path: Path,
) -> None:
    source = Path(__file__).resolve().parents[1] / "datasets" / "demo_ai_assistant"
    dataset = load_demo_dataset(source)
    arena = _compute_arena_metrics(dataset.records_by_file["eval_results.json"])
    changes = _compute_telemetry_changes(
        dataset.records_by_file["telemetry_events.json"],
        dataset.manifest["declared_changes"],
    )

    assert arena["completion_rates"] == {"A": "0.76", "B": "0.84", "C": "0.92"}
    assert arena["c_agent_failure_rate"] == "0.04"
    assert arena["cost_per_completed_task_usd"]["C"] == "0.39"
    assert changes == {
        "activation_change": Decimal("0.31"),
        "wau_change": Decimal("0.18"),
        "w4_retention_change": Decimal("-0.12"),
        "satisfaction_change": Decimal("-0.08"),
        "cost_change": Decimal("0.37"),
    }

    tampered = tmp_path / "dataset"
    shutil.copytree(source, tampered)
    billing_path = tampered / "finops_billing.json"
    billing = json.loads(billing_path.read_text(encoding="utf-8"))
    billing["records"][0]["payload"]["cost_usd"] = "9.99"
    billing_path.write_text(json.dumps(billing, indent=2), encoding="utf-8")
    manifest_path = tampered / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["checksums_sha256"]["finops_billing.json"] = hashlib.sha256(
        billing_path.read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="costs must agree"):
        load_demo_dataset(tampered)
