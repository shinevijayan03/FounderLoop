"""Redact sensitive strings before a product signal crosses into persistence."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Any

from founderloop.domain.models import ProductSignal
from founderloop.telemetry.redaction import redact_text


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value).text
    if isinstance(value, Mapping):
        return {
            _pseudonymize_identifier(str(key)) or "redacted": _redact_value(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    return value


def _pseudonymize_identifier(value: str | None) -> str | None:
    if value is None or redact_text(value).text == value:
        return value
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]
    return f"redacted_{digest}"


def redact_product_signal(signal: ProductSignal) -> ProductSignal:
    """Return a canonical signal with no supported secret/PII pattern in stored strings."""

    document = signal.model_dump(mode="json")
    document["source_event_id"] = _pseudonymize_identifier(signal.source_event_id)
    document["session_id"] = _pseudonymize_identifier(signal.session_id)
    document["user_ref"] = _pseudonymize_identifier(signal.user_ref)
    document["cohort_refs"] = [
        _pseudonymize_identifier(item) or "redacted" for item in signal.cohort_refs
    ]
    document["payload"] = _redact_value(document["payload"])
    document["provenance"] = {
        "connector": _redact_value(document["provenance"]["connector"]),
        "source_uri": _redact_value(document["provenance"]["source_uri"]),
        "checksum_sha256": document["provenance"]["checksum_sha256"],
    }
    return ProductSignal.model_validate(document)
