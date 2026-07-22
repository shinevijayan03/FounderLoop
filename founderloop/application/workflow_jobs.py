"""Durable idempotent records for versioned workflow requests."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from founderloop.adapters.sqlite.connection import managed_connection
from founderloop.domain.errors import IdempotencyConflictError


class WorkflowJobRegistry:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    def initialize(self) -> None:
        with managed_connection(self.database_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_jobs (
                    org_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    body_hash TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    body_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    PRIMARY KEY (org_id, kind, idempotency_key),
                    UNIQUE (job_id)
                )
                """
            )

    def create_or_replay(
        self, *, org_id: str, kind: str, idempotency_key: str, body: dict[str, Any]
    ) -> tuple[dict[str, Any], bool]:
        body_json = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
        body_hash = hashlib.sha256(body_json.encode()).hexdigest()
        job_id = str(
            uuid5(
                NAMESPACE_URL,
                f"founderloop:job:{org_id}:{kind}:{idempotency_key}:{body_hash}",
            )
        )
        with managed_connection(self.database_path, row_factory=True) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM workflow_jobs WHERE org_id=? AND kind=? AND idempotency_key=?",
                (org_id, kind, idempotency_key),
            ).fetchone()
            if row is not None:
                if row["body_hash"] != body_hash:
                    raise IdempotencyConflictError(
                        "idempotency key already belongs to a different workflow request"
                    )
                return self._result(row), False
            connection.execute(
                "INSERT INTO workflow_jobs VALUES (?, ?, ?, ?, ?, ?, ?)",
                (org_id, kind, idempotency_key, body_hash, job_id, body_json, "queued"),
            )
        return {
            "job_id": job_id,
            "kind": kind,
            "status": "queued",
            "request": body,
        }, True

    def list(self, *, org_id: str, kind: str) -> list[dict[str, Any]]:
        with managed_connection(self.database_path, row_factory=True) as connection:
            rows = connection.execute(
                "SELECT * FROM workflow_jobs WHERE org_id=? AND kind=? ORDER BY job_id",
                (org_id, kind),
            ).fetchall()
        return [self._result(row) for row in rows]

    @staticmethod
    def _result(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "job_id": str(row["job_id"]),
            "kind": str(row["kind"]),
            "status": str(row["status"]),
            "request": json.loads(str(row["body_json"])),
        }
