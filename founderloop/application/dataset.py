"""Strict loading and integrity checks for the bundled synthetic demo dataset."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

_EXPECTED_COUNTS = {
    "agent_traces.json": 120,
    "eval_results.json": 90,
    "feedback_comments.json": 50,
    "finops_billing.json": 120,
    "interview_transcripts.json": 10,
    "telemetry_events.json": 500,
}


@dataclass(frozen=True, slots=True)
class DemoDataset:
    manifest: dict[str, Any]
    records_by_file: dict[str, list[dict[str, Any]]]

    @property
    def signal_records(self) -> list[dict[str, Any]]:
        names = (
            "feedback_comments.json",
            "interview_transcripts.json",
            "telemetry_events.json",
            "agent_traces.json",
            "finops_billing.json",
        )
        return [record for name in names for record in self.records_by_file[name]]


def load_demo_dataset(dataset_dir: str | Path) -> DemoDataset:
    """Load the versioned fixture after count, checksum, and safety-label validation."""

    root = Path(dataset_dir).resolve()
    manifest_path = root / "manifest.json"
    manifest = _read_json(manifest_path)
    if manifest.get("dataset_version") != "demo-ai-assistant-v1":
        raise ValueError("unsupported demo dataset version")
    if manifest.get("label") != "synthetic_demo_only":
        raise ValueError("demo dataset must be visibly labelled synthetic")

    counts = manifest.get("record_counts", {})
    checksums = manifest.get("checksums_sha256", {})
    if counts != _EXPECTED_COUNTS:
        raise ValueError("demo manifest does not contain the exact versioned fixture inventory")
    if set(counts) != set(checksums):
        raise ValueError("manifest count and checksum inventories differ")

    records_by_file: dict[str, list[dict[str, Any]]] = {}
    for filename in sorted(counts):
        if Path(filename).name != filename or not filename.endswith(".json"):
            raise ValueError("unsafe fixture filename in manifest")
        path = root / filename
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != checksums[filename]:
            raise ValueError(f"fixture checksum mismatch: {filename}")
        document = json.loads(raw)
        if document.get("dataset_version") != manifest["dataset_version"]:
            raise ValueError(f"fixture version mismatch: {filename}")
        if document.get("label") != "synthetic_demo_only":
            raise ValueError(f"fixture safety label missing: {filename}")
        records = document.get("records")
        if not isinstance(records, list) or len(records) != counts[filename]:
            raise ValueError(f"fixture count mismatch: {filename}")
        if any(not isinstance(record, dict) for record in records):
            raise ValueError(f"fixture records must be JSON objects: {filename}")
        records_by_file[filename] = records
    _validate_relations(records_by_file, manifest)
    return DemoDataset(manifest=manifest, records_by_file=records_by_file)


def _read_json(path: Path) -> dict[str, Any]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"expected JSON object: {path.name}")
    return document


def _validate_relations(
    records_by_file: dict[str, list[dict[str, Any]]], manifest: dict[str, Any]
) -> None:
    signal_files = set(_EXPECTED_COUNTS) - {"eval_results.json"}
    signals = [record for name in signal_files for record in records_by_file[name]]
    signal_ids = [str(record.get("signal_id", "")) for record in signals]
    natural_keys = [
        (str(record.get("org_id", "")), str(record.get("source_event_id", "")))
        for record in signals
    ]
    if "" in signal_ids or len(signal_ids) != len(set(signal_ids)):
        raise ValueError("demo signals require unique non-empty signal IDs")
    if any(not all(key) for key in natural_keys) or len(natural_keys) != len(set(natural_keys)):
        raise ValueError("demo signals require unique non-empty source event keys")
    expected_org = str(manifest.get("organization_id", ""))
    if not expected_org or any(str(record.get("org_id", "")) != expected_org for record in signals):
        raise ValueError("every demo signal must belong to the manifest organization")

    trace_costs = {
        str(record.get("payload", {}).get("trace_id", "")): Decimal(
            str(record.get("payload", {}).get("cost_usd", "NaN"))
        )
        for record in records_by_file["agent_traces.json"]
    }
    billing_costs = {
        str(record.get("payload", {}).get("billing_id", "")): Decimal(
            str(record.get("payload", {}).get("cost_usd", "NaN"))
        )
        for record in records_by_file["finops_billing.json"]
    }
    if (
        "" in trace_costs
        or set(billing_costs) != set(trace_costs)
        or len(billing_costs) != _EXPECTED_COUNTS["finops_billing.json"]
    ):
        raise ValueError("demo trace and billing records must join one-to-one")
    if any(trace_costs[trace_id] != billing_costs[trace_id] for trace_id in trace_costs):
        raise ValueError("demo trace and billing costs must agree for every joined record")
    joined_total = sum(trace_costs.values(), Decimal(0))
    if joined_total != sum(billing_costs.values(), Decimal(0)) or joined_total != Decimal(
        str(manifest.get("joined_cost_total_usd", "NaN"))
    ):
        raise ValueError("demo trace and billing totals must match the manifest")

    negative_feedback = [
        record
        for record in records_by_file["feedback_comments.json"]
        if int(record.get("payload", {}).get("rating", 0)) <= 2
    ]
    context_switching = [
        record
        for record in negative_feedback
        if "switching context" in str(record.get("payload", {}).get("qualitative_text", "")).lower()
    ]
    if (len(negative_feedback), len(context_switching)) != (21, 13):
        raise ValueError("demo feedback must preserve the declared 13/21 context-switch share")
