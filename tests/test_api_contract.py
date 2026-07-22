from __future__ import annotations

from copy import deepcopy

import pytest


def test_api_health_live_and_ready_report_offline_demo_mode(api_client):
    live = api_client.get("/health/live")
    ready = api_client.get("/health/ready")

    assert live.status_code == 200
    assert live.json()["status"] == "live"
    assert ready.status_code == 200
    body = ready.json()
    assert body["status"] == "ready"
    assert body["database"] == "ready"
    assert body["ledger"] == "verified"
    assert body["provider"]["kind"] == "deterministic"
    assert body["provider"]["network_used"] is False


def test_openapi_schema_exposes_versioned_contract_and_strict_signal_schema(api_client):
    response = api_client.get("/openapi.json")
    assert response.status_code == 200
    document = response.json()
    expected_paths = {
        "/api/v1/signals",
        "/api/v1/signals/batch",
        "/api/v1/investigations",
        "/api/v1/hypotheses",
        "/api/v1/arenas",
        "/api/v1/decisions",
        "/health/live",
        "/health/ready",
    }
    assert expected_paths.issubset(document["paths"])
    signal_schema = document["components"]["schemas"]["ProductSignal"]
    assert signal_schema["additionalProperties"] is False
    assert set(signal_schema["required"]) >= {
        "schema_version",
        "signal_id",
        "org_id",
        "source_type",
        "source_event_id",
        "occurred_at",
        "ingested_at",
        "session_id",
        "payload",
        "provenance",
    }


@pytest.mark.integration
def test_it_api_001_002_demo_signal_create_and_idempotent_replay(
    api_client, signal_payload_factory
):
    payload = signal_payload_factory()
    headers = {"Idempotency-Key": "demo-signal-001"}
    created = api_client.post("/api/v1/signals", json=payload, headers=headers)
    replay = api_client.post("/api/v1/signals", json=payload, headers=headers)

    assert created.status_code == 201
    assert replay.status_code == 200
    assert created.json()["signal_id"] == replay.json()["signal_id"]
    assert replay.json()["duplicate"] is True
    listed = api_client.get("/api/v1/signals")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1


@pytest.mark.integration
def test_it_api_002_changed_body_under_same_key_is_rfc_9457_conflict(
    api_client, signal_payload_factory
):
    payload = signal_payload_factory()
    headers = {"Idempotency-Key": "demo-signal-conflict"}
    assert api_client.post("/api/v1/signals", json=payload, headers=headers).status_code == 201
    changed = deepcopy(payload)
    changed["payload"]["metric_value"] = 0
    response = api_client.post("/api/v1/signals", json=changed, headers=headers)

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    problem = response.json()
    assert problem["status"] == 409
    assert problem["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert problem["request_id"]
    assert api_client.get("/api/v1/signals").json()["total"] == 1


@pytest.mark.integration
def test_it_api_010_unknown_field_returns_safe_schema_problem(
    api_client, signal_payload_factory, tmp_path
):
    payload = signal_payload_factory(untrusted_extra="not allowed")
    response = api_client.post("/api/v1/signals", json=payload)

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    problem = response.json()
    assert problem["code"] == "VALIDATION_ERROR"
    assert problem["errors"]
    assert "untrusted_extra" in str(problem["errors"])
    serialized = response.text
    assert str(tmp_path) not in serialized
    assert "Traceback" not in serialized
    assert "provider response" not in serialized.lower()


@pytest.mark.integration
def test_it_api_004_batch_limit_rejects_before_any_persistence(api_client, signal_payload_factory):
    payload = signal_payload_factory()
    response = api_client.post("/api/v1/signals/batch", json={"signals": [payload] * 1001})

    assert response.status_code == 413
    assert response.json()["code"] == "BATCH_LIMIT_EXCEEDED"
    assert api_client.get("/api/v1/signals").json()["total"] == 0
