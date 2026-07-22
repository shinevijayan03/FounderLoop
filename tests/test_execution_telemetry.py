from __future__ import annotations

from pathlib import Path

import pytest

from tests._contracts import field, symbol


@pytest.mark.security
@pytest.mark.parametrize(
    "unsafe_name",
    [
        "../escape.md",
        "..\\escape.md",
        "/absolute/escape.md",
        "C:\\Windows\\escape.md",
        "CON",
        "pr" + chr(0x043E) + "ject.md",
    ],
)
def test_sec_api_005_execution_package_rejects_unsafe_paths(
    tmp_path, decision_draft_factory, unsafe_name
):
    builder_type = symbol("founderloop.execution.package_builder", "BuildExecutionPackage")
    unsafe_type = symbol("founderloop.domain.errors", "UnsafeArtifactPathError")
    package_root = tmp_path / "packages"
    builder = builder_type(package_root=package_root)

    with pytest.raises(unsafe_type):
        builder.build(
            decision=decision_draft_factory(),
            requested_artifacts=[{"kind": "prd", "filename": unsafe_name}],
        )

    assert not package_root.exists() or list(package_root.rglob("*")) == []


def test_st_e2e_003_execution_package_is_traceable_and_confined(tmp_path, decision_draft_factory):
    builder_type = symbol("founderloop.execution.package_builder", "BuildExecutionPackage")
    package_root = tmp_path / "packages"
    package = builder_type(package_root=package_root).build(
        decision={"decision_id": "DEC-000047", **decision_draft_factory()},
        requested_artifacts=[
            {"kind": "prd", "filename": "PRD.md"},
            {"kind": "acceptance_criteria", "filename": "ACCEPTANCE_CRITERIA.md"},
            {"kind": "issue_draft", "filename": "ISSUE_DRAFT.md"},
            {"kind": "rollout", "filename": "ROLLOUT.json"},
        ],
    )

    artifact_paths = [Path(field(item, "path")).resolve() for item in field(package, "artifacts")]
    root = package_root.resolve()
    assert len(artifact_paths) == 4
    assert all(path.is_relative_to(root) for path in artifact_paths)
    assert all(path.exists() for path in artifact_paths)
    assert all("DEC-000047" in path.read_text(encoding="utf-8") for path in artifact_paths)
    manifest = Path(field(package, "manifest_path"))
    assert manifest.is_file()
    assert "DEC-000047" in manifest.read_text(encoding="utf-8")


@pytest.mark.security
def test_sec_dat_001_redacts_seeded_sensitive_patterns_before_persistence():
    redact_text = symbol("founderloop.telemetry.redaction", "redact_text")
    raw_values = [
        "founder@example.com",
        "+1 415 555 2671",
        "sk-exampleSecretKey1234567890",
        "Bearer secret-token-value-1234567890",
    ]
    result = redact_text(" | ".join(raw_values))
    redacted = field(result, "text")

    assert all(raw not in redacted for raw in raw_values)
    assert {"email", "phone", "api_key", "bearer_token"}.issubset(
        set(field(result, "redaction_types"))
    )


def test_flight_recorder_orders_events_and_never_logs_raw_content():
    recorder_type = symbol("founderloop.telemetry.flight_recorder", "FlightRecorder")
    recorder = recorder_type()
    org_id = "3f654879-23a8-49f1-889f-f198438e393a"
    secret = "Bearer secret-token-value-1234567890"

    recorder.record(
        org_id=org_id,
        correlation_id="job-001",
        stage="provider.completed",
        occurred_at="2026-07-22T10:00:02Z",
        safe_message=f"provider completed {secret}",
    )
    recorder.record(
        org_id=org_id,
        correlation_id="job-001",
        stage="signal.ingested",
        occurred_at="2026-07-22T10:00:00Z",
        safe_message="signal accepted",
    )
    recorder.record(
        org_id=org_id,
        correlation_id="job-001",
        stage="graph.projected",
        occurred_at="2026-07-22T10:00:01Z",
        safe_message="projection complete",
    )

    events = recorder.list_events(org_id=org_id, correlation_id="job-001")
    assert [field(item, "stage") for item in events] == [
        "signal.ingested",
        "graph.projected",
        "provider.completed",
    ]
    assert [field(item, "sequence") for item in events] == [1, 2, 3]
    assert secret not in "".join(field(item, "safe_message") for item in events)
