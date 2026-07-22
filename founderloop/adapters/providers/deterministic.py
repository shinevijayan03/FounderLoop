"""Credential-free deterministic structured provider for tests and local demos."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from founderloop.ports.models import ProviderResult, StructuredRequest


class DeterministicStructuredProvider:
    def __init__(self, seed: int = 0) -> None:
        self.seed = seed
        self.network_calls = 0

    def generate(self, request: StructuredRequest) -> ProviderResult[dict[str, Any]]:
        request_json = json.dumps(
            request.model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        digest = hashlib.sha256(f"{self.seed}:{request_json}".encode()).hexdigest()
        raw_signals = request.payload.get("signals", [])
        signals = raw_signals if isinstance(raw_signals, list) else []
        signal_ids = sorted(
            str(signal.get("signal_id"))
            for signal in signals
            if isinstance(signal, dict) and signal.get("signal_id") is not None
        )
        output: dict[str, Any] = {
            "hypothesis": {
                "hypothesis_id": f"HYP-{int(digest[:8], 16) % 1_000_000:06d}",
                "target_metric": request.payload.get("target_metric", "task_completion_rate"),
                "evidence_signal_ids": signal_ids,
                "template_version": request.template_version,
            },
            "arena": {
                "variants": [
                    {
                        "kind": "A",
                        "mode": "prompt_only",
                        "tools": [],
                        "approval_required": False,
                    },
                    {
                        "kind": "B",
                        "mode": "guided",
                        "tools": [],
                        "approval_required": True,
                    },
                    {
                        "kind": "C",
                        "mode": "bounded_agent",
                        "tools": ["demo.create_draft"],
                        "approval_required": True,
                        "fallback_variant": "B",
                    },
                ]
            },
            "request_digest": digest,
        }
        canonical_json = json.dumps(
            output,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        return ProviderResult[dict[str, Any]](
            output=output,
            canonical_json=canonical_json,
            provider="deterministic",
            template_version=request.template_version,
            network_used=False,
        )
