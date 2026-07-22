"""Small durable idempotency-key registry used by the HTTP boundary."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from founderloop.adapters.sqlite.connection import managed_connection


class IdempotencyRegistry:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with managed_connection(self.database_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS api_idempotency (
                    org_id TEXT NOT NULL,
                    route TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    body_hash TEXT NOT NULL,
                    PRIMARY KEY (org_id, route, idempotency_key)
                )
                """
            )

    def claim(
        self, *, org_id: str, route: str, key: str, body: Any
    ) -> Literal["absent", "replay", "conflict"]:
        digest = self._digest(body)
        with managed_connection(self.database_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT body_hash FROM api_idempotency "
                "WHERE org_id=? AND route=? AND idempotency_key=?",
                (org_id, route, key),
            ).fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO api_idempotency VALUES (?, ?, ?, ?)",
                    (org_id, route, key, digest),
                )
                return "absent"
            return "replay" if row[0] == digest else "conflict"

    @staticmethod
    def _digest(body: Any) -> str:
        encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()
        return hashlib.sha256(encoded).hexdigest()
