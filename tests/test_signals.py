from __future__ import annotations

from copy import deepcopy
from math import inf, nan

import pytest
from pydantic import ValidationError

from tests._contracts import field, symbol, validate


def product_signal(payload):
    return validate(symbol("founderloop.domain.models", "ProductSignal"), payload)


@pytest.mark.parametrize(
    "source_type",
    [
        "telemetry",
        "user_feedback",
        "interview_transcript",
        "ai_trace",
        "eval_result",
        "finops_cost",
    ],
)
def test_ut_sig_001_accepts_each_discriminated_source(signal_payload_factory, source_type):
    signal = product_signal(signal_payload_factory(source_type))
    assert str(field(signal, "source_type")).endswith(source_type)


@pytest.mark.parametrize(
    "required_field",
    [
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
    ],
)
def test_ut_sig_001_rejects_missing_required_fields(signal_payload_factory, required_field):
    payload = signal_payload_factory()
    payload.pop(required_field)
    with pytest.raises(ValidationError) as exc_info:
        product_signal(payload)
    assert required_field in str(exc_info.value)


def test_ut_sig_001_rejects_unknown_top_level_field(signal_payload_factory):
    with pytest.raises(ValidationError) as exc_info:
        product_signal(signal_payload_factory(untrusted_extra="must-not-be-ignored"))
    assert "untrusted_extra" in str(exc_info.value)


def test_ut_sig_002_normalizes_offset_timestamp_to_utc(signal_payload_factory):
    signal = product_signal(
        signal_payload_factory(
            occurred_at="2026-07-20T15:45:30+05:30",
            ingested_at="2026-07-20T10:15:32Z",
        )
    )
    assert field(signal, "occurred_at").isoformat().replace("+00:00", "Z") == "2026-07-20T10:15:30Z"


@pytest.mark.parametrize(
    ("field_name", "timestamp"),
    [
        ("occurred_at", "2026-07-20T10:15:30"),
        ("occurred_at", "2026-02-30T10:15:30Z"),
        ("occurred_at", "2026-07-20T10:21:00Z"),
    ],
)
def test_ut_sig_002_rejects_naive_impossible_and_future_skew(
    signal_payload_factory, field_name, timestamp
):
    with pytest.raises(ValidationError):
        product_signal(signal_payload_factory(**{field_name: timestamp}))


@pytest.mark.parametrize(
    ("source_type", "payload_patch"),
    [
        ("telemetry", {"metric_value": nan}),
        ("telemetry", {"metric_value": inf}),
        ("ai_trace", {"latency_ms": -0.001}),
        ("finops_cost", {"cost_usd": "-0.01"}),
        ("user_feedback", {"rating": 0}),
        ("user_feedback", {"rating": 6}),
        ("user_feedback", {"qualitative_text": "x" * 10_001}),
    ],
)
def test_ut_sig_004_rejects_invalid_numeric_and_length_boundaries(
    signal_payload_factory, source_type, payload_patch
):
    raw = signal_payload_factory(source_type)
    raw["payload"].update(payload_patch)
    with pytest.raises(ValidationError):
        product_signal(raw)


def test_ut_sig_004_preserves_bounded_unicode(signal_payload_factory):
    raw = signal_payload_factory("user_feedback")
    raw["payload"]["qualitative_text"] = "कार्य पूर्ण नहीं हुआ — switch context 🔁"
    signal = product_signal(raw)
    assert "कार्य" in field(field(signal, "payload"), "qualitative_text")


def test_ut_sig_003_sqlite_repository_is_idempotent_and_conflict_safe(
    tmp_path, signal_payload_factory
):
    repository_type = symbol(
        "founderloop.adapters.sqlite.signal_repository", "SQLiteSignalRepository"
    )
    conflict_type = symbol("founderloop.domain.errors", "SignalConflictError")
    repository = repository_type(tmp_path / "signals.sqlite3")
    repository.initialize()

    original = product_signal(signal_payload_factory())
    first, first_created = repository.add(original)
    replay, replay_created = repository.add(original)
    conflicting_raw = deepcopy(signal_payload_factory())
    conflicting_raw["payload"]["metric_value"] = 0

    assert first_created is True
    assert replay_created is False
    assert field(first, "signal_id") == field(replay, "signal_id")
    with pytest.raises(conflict_type):
        repository.add(product_signal(conflicting_raw))
    assert repository.count(field(original, "org_id")) == 1
