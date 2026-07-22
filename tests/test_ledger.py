from __future__ import annotations

import hashlib
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest

from tests._contracts import field, symbol, validate


def _repository(tmp_path):
    repository_type = symbol(
        "founderloop.adapters.sqlite.decision_repository", "SQLiteDecisionRepository"
    )
    repository = repository_type(
        database_path=tmp_path / "founderloop.sqlite3",
        projection_path=tmp_path / "DECISIONS.md",
    )
    repository.initialize()
    return repository


def _draft(payload):
    return validate(symbol("founderloop.domain.models", "DecisionDraft"), payload)


@pytest.mark.integration
def test_it_led_001_hash_chain_links_genesis_and_second_record(
    tmp_path, decision_draft_factory, org_uuid
):
    repository = _repository(tmp_path)
    first = repository.append(_draft(decision_draft_factory(1)))
    second = repository.append(_draft(decision_draft_factory(2)))

    assert field(first, "decision_id") == "DEC-000001"
    assert field(second, "decision_id") == "DEC-000002"
    assert field(first, "previous_hash") == "0" * 64
    assert field(second, "previous_hash") == field(first, "record_hash")
    for record in (first, second):
        expected = hashlib.sha256(
            bytes.fromhex(field(record, "previous_hash"))
            + field(record, "canonical_hash_payload").encode("utf-8")
        ).hexdigest()
        assert field(record, "record_hash") == expected
    verification = repository.verify_chain(org_uuid)
    assert field(verification, "valid") is True
    assert field(verification, "record_count") == 2
    projection = (tmp_path / "DECISIONS.md").read_text(encoding="utf-8")
    assert projection.index("DEC-000001") < projection.index("DEC-000002")


@pytest.mark.integration
def test_it_led_002_sql_update_and_delete_are_rejected(tmp_path, decision_draft_factory, org_uuid):
    repository = _repository(tmp_path)
    record = repository.append(_draft(decision_draft_factory()))
    database_path = tmp_path / "founderloop.sqlite3"

    with sqlite3.connect(database_path) as connection:
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute(
                "UPDATE decisions SET rationale = ? WHERE decision_id = ?",
                ("tampered", field(record, "decision_id")),
            )
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute(
                "DELETE FROM decisions WHERE decision_id = ?", (field(record, "decision_id"),)
            )

    assert field(repository.verify_chain(org_uuid), "valid") is True


@pytest.mark.integration
def test_it_led_idempotency_replay_returns_same_record_and_conflict_does_not_mutate(
    tmp_path, decision_draft_factory, org_uuid
):
    repository = _repository(tmp_path)
    conflict_type = symbol("founderloop.domain.errors", "IdempotencyConflictError")
    draft = decision_draft_factory()
    first = repository.append(_draft(draft), idempotency_key="decision-replay-001")
    replay = repository.append(_draft(draft), idempotency_key="decision-replay-001")
    changed = deepcopy(draft)
    changed["rationale"] = "Different body under the same key."

    assert field(replay, "decision_id") == field(first, "decision_id")
    assert field(replay, "record_hash") == field(first, "record_hash")
    with pytest.raises(conflict_type):
        repository.append(_draft(changed), idempotency_key="decision-replay-001")
    verification = repository.verify_chain(org_uuid)
    assert field(verification, "valid") is True
    assert field(verification, "record_count") == 1


@pytest.mark.integration
def test_it_led_005_concurrent_appends_are_serialized_without_loss(
    tmp_path, decision_draft_factory, org_uuid
):
    repository = _repository(tmp_path)
    drafts = [_draft(decision_draft_factory(sequence)) for sequence in range(1, 21)]

    with ThreadPoolExecutor(max_workers=8) as executor:
        records = list(executor.map(repository.append, drafts))

    ids = sorted(field(record, "decision_id") for record in records)
    assert ids == [f"DEC-{sequence:06d}" for sequence in range(1, 21)]
    assert len({field(record, "record_hash") for record in records}) == 20
    verification = repository.verify_chain(org_uuid)
    assert field(verification, "valid") is True
    assert field(verification, "record_count") == 20
    assert (
        repository.render_projection(org_uuid).encode("utf-8")
        == (tmp_path / "DECISIONS.md").read_bytes()
    )


@pytest.mark.integration
def test_it_led_004_projection_tamper_fails_closed_before_next_append(
    tmp_path, decision_draft_factory, org_uuid
):
    repository = _repository(tmp_path)
    repository.append(_draft(decision_draft_factory()))
    projection_path = tmp_path / "DECISIONS.md"
    projection_path.write_text("tampered projection", encoding="utf-8")
    integrity_type = symbol("founderloop.domain.errors", "LedgerIntegrityError")

    with pytest.raises(integrity_type) as exc_info:
        repository.append(_draft(decision_draft_factory(2)))

    assert getattr(exc_info.value, "code", None) == "LEDGER_INTEGRITY_FAILURE"
    verification = repository.verify_chain(org_uuid)
    assert field(verification, "valid") is False
    assert field(verification, "record_count") == 1


@pytest.mark.integration
@pytest.mark.skipif(sys.platform != "win32", reason="Windows enforces open-file rename locks")
def test_it_led_read_operations_release_database_file_handles(tmp_path, org_uuid):
    repository = _repository(tmp_path)

    assert field(repository.verify_chain(org_uuid), "valid") is True
    repository.render_projection(org_uuid)

    database_path = tmp_path / "founderloop.sqlite3"
    moved_path = tmp_path / "founderloop-moved.sqlite3"
    database_path.rename(moved_path)
    moved_path.rename(database_path)
