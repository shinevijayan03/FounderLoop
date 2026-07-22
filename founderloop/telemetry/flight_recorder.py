"""In-process causally ordered flight recorder with boundary redaction."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from founderloop.domain.models import FlightEvent
from founderloop.telemetry.redaction import redact_text


@dataclass(frozen=True, slots=True)
class _RecordedEvent:
    insertion_order: int
    org_id: UUID
    correlation_id: str
    stage: str
    occurred_at: datetime
    safe_message: str
    run_id: str | None
    duration_ms: Decimal | None
    cost_usd: Decimal | None
    state: str | None


def _timestamp(value: datetime | str) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("flight event timestamp must include a UTC offset")
    return value.astimezone(UTC)


class FlightRecorder:
    """Record safe summaries and return them in causal timestamp order."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._events: list[_RecordedEvent] = []
        self._next_insertion_order = 1

    def record(
        self,
        *,
        org_id: UUID | str,
        correlation_id: str,
        stage: str,
        occurred_at: datetime | str,
        safe_message: str,
        run_id: str | None = None,
        duration_ms: Decimal | int | float | str | None = None,
        cost_usd: Decimal | int | float | str | None = None,
        state: str | None = None,
        **unsupported_raw_fields: Any,
    ) -> FlightEvent:
        """Record one event; unrecognized fields are rejected to prevent raw logging."""

        if unsupported_raw_fields:
            names = ", ".join(sorted(unsupported_raw_fields))
            raise ValueError(f"unsupported flight event fields: {names}")
        message = redact_text(safe_message).text
        event = _RecordedEvent(
            insertion_order=0,
            org_id=UUID(str(org_id)),
            correlation_id=correlation_id,
            stage=stage,
            occurred_at=_timestamp(occurred_at),
            safe_message=message,
            run_id=run_id,
            duration_ms=None if duration_ms is None else Decimal(str(duration_ms)),
            cost_usd=None if cost_usd is None else Decimal(str(cost_usd)),
            state=state,
        )
        self._to_domain(event, 1)
        with self._lock:
            event = _RecordedEvent(
                insertion_order=self._next_insertion_order,
                org_id=event.org_id,
                correlation_id=event.correlation_id,
                stage=event.stage,
                occurred_at=event.occurred_at,
                safe_message=event.safe_message,
                run_id=event.run_id,
                duration_ms=event.duration_ms,
                cost_usd=event.cost_usd,
                state=event.state,
            )
            self._next_insertion_order += 1
            self._events.append(event)
            matching = self._matching(event.org_id, event.correlation_id)
            sequence = matching.index(event) + 1
        return self._to_domain(event, sequence)

    def list_events(
        self, *, org_id: UUID | str, correlation_id: str | None = None
    ) -> list[FlightEvent]:
        """List an organization's events with sequence assigned after causal sorting."""

        normalized_org = UUID(str(org_id))
        with self._lock:
            events = self._matching(normalized_org, correlation_id)
            return [
                self._to_domain(event, sequence) for sequence, event in enumerate(events, start=1)
            ]

    def _matching(self, org_id: UUID, correlation_id: str | None) -> list[_RecordedEvent]:
        return sorted(
            (
                event
                for event in self._events
                if event.org_id == org_id
                and (correlation_id is None or event.correlation_id == correlation_id)
            ),
            key=lambda event: (event.occurred_at, event.insertion_order),
        )

    @staticmethod
    def _to_domain(event: _RecordedEvent, sequence: int) -> FlightEvent:
        return FlightEvent(
            org_id=event.org_id,
            correlation_id=event.correlation_id,
            sequence=sequence,
            stage=event.stage,
            occurred_at=event.occurred_at,
            safe_message=event.safe_message,
            run_id=event.run_id,
            duration_ms=event.duration_ms,
            cost_usd=event.cost_usd,
            state=event.state,
        )
