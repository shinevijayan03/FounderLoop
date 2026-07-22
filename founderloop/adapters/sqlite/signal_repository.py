"""Authoritative tenant-scoped SQLite storage for canonical product signals."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from founderloop.domain.errors import SignalConflictError
from founderloop.domain.models import ProductSignal
from founderloop.ports.models import SignalPage, SignalQuery
from founderloop.signals.canonical import canonical_signal_json, signal_body_hash
from founderloop.signals.redaction import redact_product_signal


class SQLiteSignalRepository:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self._write_lock = threading.RLock()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._write_lock, self._connection() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS signals (
                    org_id TEXT NOT NULL,
                    signal_id TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_event_id TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    ingested_at TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    user_ref TEXT,
                    signal_json TEXT NOT NULL,
                    body_hash TEXT NOT NULL,
                    PRIMARY KEY (org_id, signal_id),
                    UNIQUE (org_id, source_type, source_event_id)
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_signals_org_occurred "
                "ON signals(org_id, occurred_at DESC, signal_id DESC)"
            )

    def add(self, signal: ProductSignal) -> tuple[ProductSignal, bool]:
        safe_signal = redact_product_signal(signal)
        canonical = canonical_signal_json(safe_signal)
        body_hash = signal_body_hash(signal)
        org_id = str(safe_signal.org_id)
        signal_id = str(safe_signal.signal_id)

        with self._write_lock, self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT signal_json, body_hash FROM signals WHERE org_id = ? AND signal_id = ?",
                (org_id, signal_id),
            ).fetchone()
            if existing is not None:
                if existing["body_hash"] != body_hash:
                    raise SignalConflictError(
                        "signal_id was already stored with a different canonical body"
                    )
                return ProductSignal.model_validate_json(existing["signal_json"]), False

            source_duplicate = connection.execute(
                """
                SELECT signal_id FROM signals
                WHERE org_id = ? AND source_type = ? AND source_event_id = ?
                """,
                (org_id, safe_signal.source_type.value, safe_signal.source_event_id),
            ).fetchone()
            if source_duplicate is not None:
                raise SignalConflictError(
                    "source event was already stored under a different signal_id"
                )

            connection.execute(
                """
                INSERT INTO signals (
                    org_id, signal_id, source_type, source_event_id, occurred_at,
                    ingested_at, session_id, user_ref, signal_json, body_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    org_id,
                    signal_id,
                    safe_signal.source_type.value,
                    safe_signal.source_event_id,
                    safe_signal.occurred_at.isoformat(),
                    safe_signal.ingested_at.isoformat(),
                    safe_signal.session_id,
                    safe_signal.user_ref,
                    canonical,
                    body_hash,
                ),
            )
        return safe_signal, True

    def count(self, org_id: UUID | str) -> int:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM signals WHERE org_id = ?", (str(org_id),)
            ).fetchone()
        return int(row["total"] if row is not None else 0)

    def list(self, org_id: UUID | str, query: SignalQuery | None = None) -> SignalPage:
        query = query or SignalQuery()
        with self._connection() as connection:
            if query.source_type is None:
                rows = connection.execute(
                    "SELECT signal_json FROM signals WHERE org_id = ? "
                    "ORDER BY occurred_at DESC, signal_id DESC LIMIT ? OFFSET ?",
                    (str(org_id), query.limit, query.offset),
                ).fetchall()
                count_row = connection.execute(
                    "SELECT COUNT(*) AS total FROM signals WHERE org_id = ?",
                    (str(org_id),),
                ).fetchone()
            else:
                rows = connection.execute(
                    "SELECT signal_json FROM signals WHERE org_id = ? AND source_type = ? "
                    "ORDER BY occurred_at DESC, signal_id DESC LIMIT ? OFFSET ?",
                    (str(org_id), query.source_type, query.limit, query.offset),
                ).fetchall()
                count_row = connection.execute(
                    "SELECT COUNT(*) AS total FROM signals WHERE org_id = ? AND source_type = ?",
                    (str(org_id), query.source_type),
                ).fetchone()
        return SignalPage(
            items=[ProductSignal.model_validate_json(row["signal_json"]) for row in rows],
            total=int(count_row["total"] if count_row is not None else 0),
        )
