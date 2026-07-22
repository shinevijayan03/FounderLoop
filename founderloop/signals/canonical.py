"""Canonical signal representations used for durable idempotency checks."""

import hashlib

from founderloop.domain.models import ProductSignal


def canonical_signal_json(signal: ProductSignal) -> str:
    return signal.canonical_json


def signal_body_hash(signal: ProductSignal) -> str:
    return hashlib.sha256(canonical_signal_json(signal).encode("utf-8")).hexdigest()
