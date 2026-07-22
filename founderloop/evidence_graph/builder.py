"""Order-independent evidence graph projection and anomaly detection."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any
from uuid import UUID

from founderloop.evidence_graph.models import (
    EvidenceGraphProjection,
    GraphAnomaly,
    GraphEdge,
    GraphNode,
)

SEMANTIC_LINK_THRESHOLD = Decimal("0.82")


def _plain(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_plain(item) for item in value]
    if isinstance(value, Enum):
        return value.value
    return value


def _canonical(value: Any) -> str:
    return json.dumps(_plain(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _field(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


class EvidenceGraphBuilder:
    """Builds an in-memory typed projection without changing source authority."""

    def project(
        self,
        signals: Sequence[Any],
        *,
        semantic_scores: Mapping[tuple[str, str], Decimal] | None = None,
        embedding_model: str | None = None,
    ) -> EvidenceGraphProjection:
        raw_records = sorted(
            (_plain(signal) for signal in signals),
            key=lambda item: str(item["signal_id"]),
        )
        unique_records: dict[str, dict[str, Any]] = {}
        for record in raw_records:
            signal_id = str(record["signal_id"])
            previous = unique_records.get(signal_id)
            if previous is not None and _canonical(previous) != _canonical(record):
                raise ValueError(f"conflicting duplicate signal in graph input: {signal_id}")
            unique_records[signal_id] = record
        records = list(unique_records.values())
        org_ids = {str(record["org_id"]) for record in records}
        if len(org_ids) != 1:
            raise ValueError("graph projection requires signals from exactly one organization")
        by_id = {str(record["signal_id"]): record for record in records}
        nodes = [self._signal_node(record) for record in records]
        edges: list[GraphEdge] = []

        membership: dict[frozenset[str], set[str]] = defaultdict(set)
        keyed_members: dict[tuple[str, str, str], list[str]] = defaultdict(list)
        for record in records:
            org_id = str(record["org_id"])
            signal_id = str(record["signal_id"])
            for key_name in ("session_id", "user_ref"):
                key_value = record.get(key_name)
                if key_value:
                    keyed_members[(org_id, key_name, str(key_value))].append(signal_id)
            for cohort in record.get("cohort_refs") or []:
                keyed_members[(org_id, "cohort_ref", str(cohort))].append(signal_id)

        for (_org_id, key_name, key_value), member_ids in keyed_members.items():
            unique_members = frozenset(member_ids)
            if len(unique_members) >= 2:
                membership[unique_members].add(f"{key_name}:{key_value}")

        for membership_ids, shared_keys in sorted(
            membership.items(), key=lambda item: (sorted(item[0]), sorted(item[1]))
        ):
            members = sorted(membership_ids)
            org_ids = {str(by_id[signal_id]["org_id"]) for signal_id in members}
            if len(org_ids) != 1:
                continue
            org_id = org_ids.pop()
            digest = hashlib.sha256("\n".join(members).encode()).hexdigest()[:16]
            context_id = f"Observation:{org_id}:{digest}"
            nodes.append(
                GraphNode(
                    node_id=context_id,
                    node_type="Observation",
                    org_id=UUID(org_id),
                    attributes={"shared_keys": sorted(shared_keys)},
                    evidence_signal_ids=members,
                )
            )
            edges.extend(
                GraphEdge(
                    source=f"Signal:{signal_id}",
                    target=context_id,
                    relation="OBSERVED_IN",
                    org_id=UUID(org_id),
                    evidence_signal_ids=members,
                )
                for signal_id in members
            )

        if semantic_scores:
            normalized_scores: dict[tuple[str, str], Decimal] = {}
            for raw_pair, raw_score in semantic_scores.items():
                left, right = sorted((str(raw_pair[0]), str(raw_pair[1])))
                pair = (left, right)
                score = Decimal(str(raw_score))
                normalized_scores[pair] = max(score, normalized_scores.get(pair, score))
            for (left, right), score in sorted(normalized_scores.items()):
                if left == right:
                    raise ValueError("semantic self-correlation is not allowed")
                if left not in by_id or right not in by_id:
                    continue
                left_org = str(by_id[left]["org_id"])
                if left_org != str(by_id[right]["org_id"]):
                    continue
                if score <= SEMANTIC_LINK_THRESHOLD:
                    continue
                if not embedding_model:
                    raise ValueError("embedding_model is required for semantic links")
                edges.append(
                    GraphEdge(
                        source=f"Signal:{left}",
                        target=f"Signal:{right}",
                        relation="CORRELATES_WITH",
                        org_id=UUID(left_org),
                        evidence_signal_ids=[left, right],
                        score=score,
                        model_version=embedding_model,
                    )
                )

        nodes.sort(key=lambda item: item.node_id)
        edges.sort(key=lambda item: (item.relation, item.source, item.target))
        snapshot = {
            "nodes": [node.model_dump(mode="json") for node in nodes],
            "edges": [edge.model_dump(mode="json") for edge in edges],
        }
        canonical_json = _canonical(snapshot)
        return EvidenceGraphProjection(
            nodes=nodes,
            edges=edges,
            canonical_json=canonical_json,
            snapshot_hash=hashlib.sha256(canonical_json.encode("utf-8")).hexdigest(),
        )

    def detect_anomalies(self, projection: EvidenceGraphProjection) -> list[GraphAnomaly]:
        signal_nodes = [node for node in projection.nodes if node.node_type == "Signal"]
        related_signals: dict[str, set[str]] = defaultdict(set)
        for edge in projection.edges:
            if edge.relation == "OBSERVED_IN":
                for signal_id in edge.evidence_signal_ids:
                    related_signals[signal_id].update(edge.evidence_signal_ids)
            elif edge.relation == "CORRELATES_WITH":
                left = edge.source.removeprefix("Signal:")
                right = edge.target.removeprefix("Signal:")
                related_signals[left].add(right)
                related_signals[right].add(left)
        qualitative_by_org: dict[UUID, list[tuple[str, str]]] = defaultdict(list)
        for node in signal_nodes:
            payload = node.attributes.get("payload", {})
            text = payload.get("qualitative_text") if isinstance(payload, Mapping) else None
            if text:
                qualitative_by_org[node.org_id].append((node.evidence_signal_ids[0], str(text)))

        anomalies: list[GraphAnomaly] = []
        for node in signal_nodes:
            payload = node.attributes.get("payload", {})
            if not isinstance(payload, Mapping) or "metric_value" not in payload:
                continue
            try:
                observed = Decimal(str(payload["metric_value"]))
                baseline = Decimal(str(payload.get("baseline", "0")))
            except (InvalidOperation, TypeError):
                continue
            if observed >= baseline:
                continue
            support: list[str] = []
            contradiction: list[str] = []
            metric_signal_id = node.evidence_signal_ids[0]
            relevant_ids = related_signals.get(metric_signal_id, set())
            for signal_id, text in qualitative_by_org[node.org_id]:
                if signal_id not in relevant_ids:
                    continue
                lowered = f" {text.lower()} "
                target = (
                    contradiction
                    if any(
                        marker in lowered
                        for marker in (" not ", " didn't ", " did not ", " no effect")
                    )
                    else support
                )
                target.append(signal_id)
            if not support or not contradiction:
                continue
            metric_name = str(payload.get("metric_name", "unknown_metric"))
            metric_signal_id = node.evidence_signal_ids[0]
            digest_input = f"{node.org_id}:{metric_signal_id}:{metric_name}:{observed}:{baseline}"
            anomalies.append(
                GraphAnomaly(
                    anomaly_id=f"ANM-{hashlib.sha256(digest_input.encode()).hexdigest()[:12]}",
                    org_id=node.org_id,
                    metric_name=metric_name,
                    observed_value=observed,
                    baseline=baseline,
                    supporting_evidence=sorted(support),
                    contradictory_evidence=sorted(contradiction),
                    causal_claim=False,
                )
            )
        return sorted(anomalies, key=lambda item: item.anomaly_id)

    @staticmethod
    def _signal_node(record: Mapping[str, Any]) -> GraphNode:
        signal_id = str(record["signal_id"])
        attributes = {
            "source_type": str(_field(record, "source_type")),
            "occurred_at": _plain(record.get("occurred_at")),
            "payload": _plain(record.get("payload", {})),
        }
        return GraphNode(
            node_id=f"Signal:{signal_id}",
            node_type="Signal",
            org_id=UUID(str(record["org_id"])),
            attributes=attributes,
            evidence_signal_ids=[signal_id],
        )
