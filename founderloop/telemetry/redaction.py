"""Deterministic redaction for text that may be persisted or logged."""

from __future__ import annotations

import re

from founderloop.domain.models import RedactionResult

_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "bearer_token",
        re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{8,}", re.IGNORECASE),
    ),
    (
        "api_key",
        re.compile(r"\b(?:sk|pk|api)[-_][A-Za-z0-9_-]{16,}\b", re.IGNORECASE),
    ),
    (
        "email",
        re.compile(r"(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])", re.IGNORECASE),
    ),
    (
        "phone",
        re.compile(r"(?<!\w)\+?\d(?:[\d ()-]{7,}\d)(?!\w)"),
    ),
)


def redact_text(text: str) -> RedactionResult:
    """Remove common credentials and direct identifiers from a text value."""

    if not isinstance(text, str):
        raise TypeError("redact_text expects a string")
    redacted = text
    found: list[str] = []
    for redaction_type, pattern in _PATTERNS:
        redacted, replacements = pattern.subn(f"[REDACTED:{redaction_type}]", redacted)
        if replacements:
            found.append(redaction_type)
    return RedactionResult(text=redacted, redaction_types=found)
