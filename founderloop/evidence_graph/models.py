"""Typed, serializable evidence graph results."""

from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GraphNode(BaseModel):
    """A typed projection node with tenant ownership."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    node_id: str = Field(min_length=1)
    node_type: str = Field(min_length=1)
    org_id: UUID
    attributes: dict[str, Any] = Field(default_factory=dict)
    evidence_signal_ids: list[str] = Field(default_factory=list)


class GraphEdge(BaseModel):
    """A deterministic relationship backed by source evidence."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    relation: str = Field(min_length=1)
    org_id: UUID
    evidence_signal_ids: list[str] = Field(min_length=1)
    score: Decimal | None = None
    model_version: str | None = None


class EvidenceGraphProjection(BaseModel):
    """Canonical graph snapshot whose hash is independent of input ordering."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    nodes: list[GraphNode]
    edges: list[GraphEdge]
    canonical_json: str
    snapshot_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


class GraphAnomaly(BaseModel):
    """An observed metric deviation with both evidence directions retained."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    anomaly_id: str
    org_id: UUID
    metric_name: str
    observed_value: Decimal
    baseline: Decimal
    supporting_evidence: list[str] = Field(min_length=1)
    contradictory_evidence: list[str] = Field(min_length=1)
    causal_claim: bool = False
