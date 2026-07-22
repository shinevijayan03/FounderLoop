"""Deterministic, evidence-only hypothesis generation."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from enum import Enum
from typing import Any

from founderloop.hypothesis.validation import validate_hypothesis


def _plain(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, Enum):
        return value.value
    return value


def _canonical(value: Any) -> str:
    return json.dumps(_plain(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _excerpt(record: Mapping[str, Any]) -> str:
    direct = record.get("excerpt")
    if direct:
        return str(direct)
    payload = record.get("payload")
    if isinstance(payload, Mapping):
        for name in ("qualitative_text", "text", "event_name", "operation"):
            if payload.get(name):
                return str(payload[name])
        return _canonical(payload)
    return "Evidence signal was observed."


class DeterministicHypothesisGenerator:
    """Maps cited evidence to a stable hypothesis without executing evidence text."""

    def __init__(self, *, template_version: str, seed: int = 20260722) -> None:
        self.template_version = template_version
        self.seed = seed

    def generate(
        self,
        *,
        evidence: Sequence[Mapping[str, Any] | Any],
        target_metric: Mapping[str, Any] | None = None,
    ) -> Any:
        raw_records = sorted(
            (_plain(item) for item in evidence),
            key=lambda item: str(item["signal_id"]),
        )
        unique_records: dict[str, dict[str, Any]] = {}
        for record in raw_records:
            signal_id = str(record["signal_id"])
            previous = unique_records.get(signal_id)
            if previous is not None and _canonical(previous) != _canonical(record):
                raise ValueError(f"conflicting duplicate evidence: {signal_id}")
            unique_records[signal_id] = record
        records = list(unique_records.values())
        if not records:
            raise ValueError("hypothesis generation requires evidence")
        org_ids = {str(record["org_id"]) for record in records}
        if len(org_ids) != 1:
            raise ValueError("all hypothesis evidence must belong to one organization")
        org_id = org_ids.pop()
        refs = []
        for record in records:
            excerpt = _excerpt(record)
            refs.append(
                {
                    "signal_id": str(record["signal_id"]),
                    "relation": str(record.get("relation", "SUPPORTS")),
                    "excerpt_hash": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
                }
            )
        supporting_records = [
            record for record in records if str(record.get("relation", "SUPPORTS")) == "SUPPORTS"
        ]
        if not supporting_records:
            raise ValueError("hypothesis generation requires supporting evidence")
        first_excerpt = _excerpt(supporting_records[0]).strip()
        problem = first_excerpt[:500] or "Observed evidence indicates a product outcome gap."
        target = dict(
            target_metric
            or {
                "name": "task_completion_rate",
                "baseline": "0.76",
                "target": "0.90",
                "window": "7d",
            }
        )
        identity = _canonical(
            {"evidence": refs, "target_metric": target, "template_version": self.template_version}
        )
        display_number = int(hashlib.sha256(identity.encode()).hexdigest()[:12], 16) % 1_000_000
        payload = {
            "hypothesis_id": f"HYP-{display_number:06d}",
            "org_id": org_id,
            "problem_statement": problem,
            "root_cause_evidence": refs,
            "target_metric": target,
            "confidence": "0.86",
            "assumptions": [
                "The observed cohort remains comparable during the evaluation window.",
                "The cited observations indicate association, not proven causation.",
            ],
            "status": "proposed",
            "provider": {
                "kind": "deterministic",
                "model": None,
                "template_version": self.template_version,
            },
        }
        evidence_index = {
            str(record["signal_id"]): {"org_id": org_id, "excerpt": _excerpt(record)}
            for record in records
        }
        return validate_hypothesis(payload, evidence_index=evidence_index)

    def generate_canonical(
        self,
        *,
        evidence: Sequence[Mapping[str, Any] | Any],
        target_metric: Mapping[str, Any] | None = None,
    ) -> str:
        return _canonical(self.generate(evidence=evidence, target_metric=target_metric))
