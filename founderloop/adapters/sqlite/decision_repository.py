"""SQLite-backed immutable decision ledger.

SQLite is the authority.  The Markdown file is a deterministic projection that is
verified before every write; it is never used to reconstruct database state.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any, ClassVar, cast
from uuid import UUID

from founderloop.domain.errors import IdempotencyConflictError, LedgerIntegrityError
from founderloop.domain.models import ChainVerification

_GENESIS_HASH = "0" * 64


def _error(error_type: type[Exception], message: str) -> Exception:
    """Construct stable domain errors without depending on optional message args."""

    try:
        return error_type(message)
    except TypeError:
        return error_type()


def _jsonable(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        payload = dict(value)
    else:
        dump = getattr(value, "model_dump", None)
        if dump is None:
            raise TypeError("decision must be a mapping or expose model_dump()")
        payload = dump(mode="json")
    return cast(dict[str, Any], json.loads(json.dumps(payload, default=str)))


def _canonical_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class SQLiteDecisionRepository:
    """Append-only, per-organization SHA-256 decision repository."""

    _lock_guard: ClassVar[threading.Lock] = threading.Lock()
    _database_locks: ClassVar[dict[str, threading.RLock]] = {}

    def __init__(
        self,
        *,
        database_path: str | Path,
        projection_path: str | Path,
        starting_decision_sequence: int = 1,
    ) -> None:
        if not 1 <= starting_decision_sequence <= 999_999:
            raise ValueError("starting_decision_sequence must be between 1 and 999999")
        self.database_path = Path(database_path)
        self.projection_path = Path(projection_path)
        self.starting_decision_sequence = starting_decision_sequence
        lock_key = str(self.database_path.resolve())
        with self._lock_guard:
            self._write_lock = self._database_locks.setdefault(lock_key, threading.RLock())

    def initialize(self) -> None:
        """Create the ledger schema, immutability triggers, and initial projection."""

        with self._write_lock:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
            self.projection_path.parent.mkdir(parents=True, exist_ok=True)
            with self._connection() as connection:
                connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS decisions (
                        org_id TEXT NOT NULL,
                        sequence INTEGER NOT NULL CHECK (sequence > 0),
                        decision_id TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        evaluation_id TEXT NOT NULL,
                        verdict TEXT NOT NULL CHECK (verdict IN ('SHIP','ITERATE','KILL')),
                        selected_variant TEXT NOT NULL CHECK (selected_variant IN ('A','B','C')),
                        rationale TEXT NOT NULL,
                        draft_json TEXT NOT NULL,
                        canonical_hash_payload TEXT NOT NULL,
                        previous_hash TEXT NOT NULL,
                        record_hash TEXT NOT NULL,
                        idempotency_key TEXT,
                        request_hash TEXT,
                        PRIMARY KEY (org_id, sequence),
                        UNIQUE (org_id, decision_id),
                        UNIQUE (org_id, idempotency_key),
                        UNIQUE (record_hash)
                    );
                    CREATE INDEX IF NOT EXISTS idx_decisions_org_sequence
                        ON decisions(org_id, sequence);
                    CREATE TRIGGER IF NOT EXISTS decisions_reject_update
                    BEFORE UPDATE ON decisions
                    BEGIN
                        SELECT RAISE(ABORT, 'decision rows are immutable');
                    END;
                    CREATE TRIGGER IF NOT EXISTS decisions_reject_delete
                    BEFORE DELETE ON decisions
                    BEGIN
                        SELECT RAISE(ABORT, 'decision rows are immutable');
                    END;
                    """
                )

                self._require_verified(connection)
                if not self.projection_path.exists():
                    self._write_projection_atomic(self._render_all(connection))

    def append(self, draft: Any, idempotency_key: str | None = None) -> Any:
        """Append one decision after verifying both the DB chain and projection."""

        draft_payload = _jsonable(draft)
        reserved_fields = {
            "decision_id",
            "previous_hash",
            "record_hash",
            "canonical_hash_payload",
        }
        if reserved_fields.intersection(draft_payload):
            raise ValueError("append expects an unhashed DecisionDraft, not a DecisionRecord")
        org_id = str(draft_payload.get("org_id", ""))
        if not org_id:
            raise ValueError("decision org_id is required")
        request_body = _canonical_json(draft_payload)
        request_hash = hashlib.sha256(request_body.encode("utf-8")).hexdigest()

        with self._write_lock:
            connection = self._connect()
            previous_projection = (
                self.projection_path.read_bytes() if self.projection_path.exists() else None
            )
            projection_replaced = False
            try:
                connection.execute("BEGIN IMMEDIATE")
                self._require_verified(connection)

                if idempotency_key is not None:
                    replay = connection.execute(
                        """
                        SELECT * FROM decisions
                        WHERE org_id = ? AND idempotency_key = ?
                        """,
                        (org_id, idempotency_key),
                    ).fetchone()
                    if replay is not None:
                        if replay["request_hash"] != request_hash:
                            raise _error(
                                IdempotencyConflictError,
                                "idempotency key already belongs to a different decision body",
                            )
                        connection.rollback()
                        return self._record_from_row(replay)

                prior = connection.execute(
                    """
                    SELECT sequence, record_hash FROM decisions
                    WHERE org_id = ? ORDER BY sequence DESC LIMIT 1
                    """,
                    (org_id,),
                ).fetchone()
                sequence = 1 if prior is None else int(prior["sequence"]) + 1
                previous_hash = _GENESIS_HASH if prior is None else str(prior["record_hash"])
                display_sequence = self.starting_decision_sequence + sequence - 1
                if display_sequence > 999_999:
                    raise OverflowError("decision display sequence exceeds DEC-999999")
                decision_id = f"DEC-{display_sequence:06d}"
                canonical_payload = _canonical_json({"decision_id": decision_id, **draft_payload})
                record_hash = hashlib.sha256(
                    bytes.fromhex(previous_hash) + canonical_payload.encode("utf-8")
                ).hexdigest()

                connection.execute(
                    """
                    INSERT INTO decisions (
                        org_id, sequence, decision_id, created_at, evaluation_id, verdict,
                        selected_variant, rationale, draft_json, canonical_hash_payload,
                        previous_hash, record_hash, idempotency_key, request_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        org_id,
                        sequence,
                        decision_id,
                        str(draft_payload["created_at"]),
                        str(draft_payload["evaluation_id"]),
                        str(draft_payload["verdict"]),
                        str(draft_payload["selected_variant"]),
                        str(draft_payload["rationale"]),
                        request_body,
                        canonical_payload,
                        previous_hash,
                        record_hash,
                        idempotency_key,
                        request_hash,
                    ),
                )
                inserted = connection.execute(
                    "SELECT * FROM decisions WHERE org_id = ? AND sequence = ?",
                    (org_id, sequence),
                ).fetchone()
                if inserted is None:
                    raise sqlite3.DatabaseError("inserted decision could not be reloaded")

                self._write_projection_atomic(self._render_all(connection))
                projection_replaced = True
                connection.commit()
                return self._record_from_row(inserted)
            except Exception:
                connection.rollback()
                if projection_replaced:
                    self._restore_projection(previous_projection)
                raise
            finally:
                connection.close()

    def verify_chain(self, org_id: UUID | str) -> ChainVerification:
        """Verify chain links, canonical rows, and exact projection bytes."""

        with self._write_lock:
            try:
                with self._connection() as connection:
                    return self._verify(connection, str(org_id))
            except (OSError, sqlite3.DatabaseError, ValueError) as exc:
                return ChainVerification(valid=False, record_count=0, error=str(exc))

    def render_projection(self, org_id: UUID | str) -> str:
        """Render the full ledger projection in deterministic chain order.

        The path is shared across tenants, so the on-disk projection always covers
        every organization.  ``org_id`` is retained by the public port contract.
        """

        del org_id
        with self._write_lock, self._connection() as connection:
            return self._render_all(connection)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    def _require_verified(self, connection: sqlite3.Connection) -> None:
        try:
            verification = self._verify(connection)
        except (OSError, sqlite3.DatabaseError, TypeError, ValueError) as exc:
            raise LedgerIntegrityError("decision ledger integrity check failed") from exc
        if not verification.valid:
            raise LedgerIntegrityError(
                verification.error or "decision ledger integrity check failed"
            )

    def _verify(
        self, connection: sqlite3.Connection, org_id: str | None = None
    ) -> ChainVerification:
        if org_id is None:
            rows = connection.execute(
                "SELECT * FROM decisions ORDER BY org_id, sequence"
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM decisions
                WHERE org_id = ? ORDER BY org_id, sequence
                """,
                (org_id,),
            ).fetchall()

        previous_by_org: dict[str, str] = {}
        count_by_org: dict[str, int] = {}
        for row in rows:
            row_org = str(row["org_id"])
            expected_sequence = count_by_org.get(row_org, 0) + 1
            if int(row["sequence"]) != expected_sequence:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="non-contiguous sequence"
                )
            expected_display_sequence = self.starting_decision_sequence + expected_sequence - 1
            if row["decision_id"] != f"DEC-{expected_display_sequence:06d}":
                return ChainVerification(
                    valid=False, record_count=len(rows), error="invalid decision ID"
                )

            draft_payload = json.loads(str(row["draft_json"]))
            expected_canonical = _canonical_json(
                {"decision_id": str(row["decision_id"]), **draft_payload}
            )
            if expected_canonical != row["canonical_hash_payload"]:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="canonical payload mismatch"
                )
            if str(draft_payload.get("rationale")) != row["rationale"]:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="decision column mismatch"
                )
            for column in (
                "org_id",
                "created_at",
                "evaluation_id",
                "verdict",
                "selected_variant",
            ):
                if str(draft_payload.get(column)) != row[column]:
                    return ChainVerification(
                        valid=False, record_count=len(rows), error="decision column mismatch"
                    )
            request_hash = hashlib.sha256(str(row["draft_json"]).encode("utf-8")).hexdigest()
            if request_hash != row["request_hash"]:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="request hash mismatch"
                )

            expected_previous = previous_by_org.get(row_org, _GENESIS_HASH)
            if row["previous_hash"] != expected_previous:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="previous hash mismatch"
                )
            expected_hash = hashlib.sha256(
                bytes.fromhex(expected_previous) + expected_canonical.encode("utf-8")
            ).hexdigest()
            if row["record_hash"] != expected_hash:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="record hash mismatch"
                )
            previous_by_org[row_org] = expected_hash
            count_by_org[row_org] = expected_sequence

        expected_projection = self._render_all(connection).encode("utf-8")
        if self.projection_path.exists():
            if self.projection_path.read_bytes() != expected_projection:
                return ChainVerification(
                    valid=False, record_count=len(rows), error="projection mismatch"
                )
        elif rows:
            return ChainVerification(
                valid=False, record_count=len(rows), error="projection missing"
            )
        return ChainVerification(valid=True, record_count=len(rows), error=None)

    def _record_from_row(self, row: sqlite3.Row) -> Any:
        draft = json.loads(str(row["draft_json"]))
        payload = {
            **draft,
            "decision_id": str(row["decision_id"]),
            "previous_hash": str(row["previous_hash"]),
            "record_hash": str(row["record_hash"]),
            "canonical_hash_payload": str(row["canonical_hash_payload"]),
        }
        from founderloop.domain.models import DecisionRecord

        return DecisionRecord.model_validate(payload)

    def _render_all(self, connection: sqlite3.Connection) -> str:
        rows = connection.execute("SELECT * FROM decisions ORDER BY org_id, sequence").fetchall()
        lines = [
            "# FounderLoop Decision Ledger",
            "",
            "> Deterministic projection of the immutable SQLite authority. Do not edit.",
            "",
        ]
        if not rows:
            lines.extend(["_No decisions recorded._", ""])
        for row in rows:
            lines.extend(
                [
                    f"## {row['decision_id']}",
                    "",
                    f"- Organization: `{row['org_id']}`",
                    f"- Created: `{row['created_at']}`",
                    f"- Previous hash: `{row['previous_hash']}`",
                    f"- Record hash: `{row['record_hash']}`",
                    "",
                    "```json",
                    str(row["canonical_hash_payload"]),
                    "```",
                    "",
                ]
            )
        return "\n".join(lines)

    def _write_projection_atomic(self, content: str) -> None:
        self._write_bytes_atomic(content.encode("utf-8"))

    def _write_bytes_atomic(self, content: bytes) -> None:
        self.projection_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=f".{self.projection_path.name}.",
                suffix=".tmp",
                dir=self.projection_path.parent,
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, self.projection_path)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def _restore_projection(self, previous: bytes | None) -> None:
        if previous is None:
            self.projection_path.unlink(missing_ok=True)
        else:
            self._write_bytes_atomic(previous)
