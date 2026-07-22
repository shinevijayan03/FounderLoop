"""Tenant-scoped reads from the authoritative SQLite decision ledger."""

from __future__ import annotations

import json
from typing import Any

from founderloop.adapters.sqlite.connection import managed_connection
from founderloop.adapters.sqlite.decision_repository import SQLiteDecisionRepository
from founderloop.domain.errors import LedgerIntegrityError


def list_ledger_decisions(
    repository: SQLiteDecisionRepository, *, org_id: str, limit: int = 50
) -> list[dict[str, Any]]:
    verification = repository.verify_chain(org_id)
    if not verification.valid:
        raise LedgerIntegrityError(verification.error or "decision ledger verification failed")

    with managed_connection(repository.database_path, row_factory=True) as connection:
        rows = connection.execute(
            "SELECT decision_id, draft_json, previous_hash, record_hash "
            "FROM decisions WHERE org_id=? ORDER BY sequence DESC LIMIT ?",
            (org_id, limit),
        ).fetchall()
    return [
        {
            **json.loads(str(row["draft_json"])),
            "decision_id": str(row["decision_id"]),
            "previous_hash": str(row["previous_hash"]),
            "record_hash": str(row["record_hash"]),
            "chain_status": "verified",
        }
        for row in rows
    ]
