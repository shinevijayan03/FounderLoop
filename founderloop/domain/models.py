"""Strict Pydantic models at FounderLoop trust boundaries."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from founderloop.domain.enums import (
    EvidenceRelation,
    HypothesisStatus,
    ProviderKind,
    SourceType,
    VariantKind,
    Verdict,
)

ShortText = Annotated[str, Field(min_length=1, max_length=256)]
LongText = Annotated[str, Field(min_length=1, max_length=10_000)]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
FiniteDecimal = Annotated[Decimal, Field(allow_inf_nan=False)]
UnitDecimal = Annotated[Decimal, Field(ge=0, le=1, allow_inf_nan=False)]
NonNegativeDecimal = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True)


class TelemetryPayload(StrictModel):
    event_name: ShortText
    metric_name: ShortText
    metric_value: FiniteDecimal
    task_outcome: ShortText
    baseline: FiniteDecimal | None = None


class UserFeedbackPayload(StrictModel):
    feedback_id: ShortText
    rating: Annotated[int, Field(ge=1, le=5)]
    qualitative_text: LongText


class InterviewTurn(StrictModel):
    speaker: ShortText
    start: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    end: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    text: LongText

    @model_validator(mode="after")
    def end_must_follow_start(self) -> InterviewTurn:
        if self.end < self.start:
            raise ValueError("turn end must be greater than or equal to start")
        return self


class InterviewTranscriptPayload(StrictModel):
    interview_id: ShortText
    consent: bool
    turns: Annotated[list[InterviewTurn], Field(min_length=1, max_length=500)]

    @model_validator(mode="after")
    def bound_aggregate_transcript_text(self) -> InterviewTranscriptPayload:
        if sum(len(turn.speaker) + len(turn.text) for turn in self.turns) > 1_000_000:
            raise ValueError("aggregate transcript text may not exceed 1,000,000 characters")
        return self


class AITracePayload(StrictModel):
    trace_id: ShortText
    span_id: ShortText
    operation: ShortText
    status: ShortText
    latency_ms: NonNegativeDecimal
    prompt_tokens: Annotated[int, Field(ge=0)]
    completion_tokens: Annotated[int, Field(ge=0)]
    cost_usd: NonNegativeDecimal


class EvalResultPayload(StrictModel):
    eval_run_id: ShortText
    case_id: ShortText
    rubric_version: ShortText
    scores: Annotated[dict[ShortText, UnitDecimal], Field(min_length=1, max_length=256)]
    deterministic: bool


class FinOpsCostPayload(StrictModel):
    billing_id: ShortText
    provider: ShortText
    cost_usd: NonNegativeDecimal
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]


SignalPayload = (
    TelemetryPayload
    | UserFeedbackPayload
    | InterviewTranscriptPayload
    | AITracePayload
    | EvalResultPayload
    | FinOpsCostPayload
)

_PAYLOAD_BY_SOURCE: dict[SourceType, type[StrictModel]] = {
    SourceType.TELEMETRY: TelemetryPayload,
    SourceType.USER_FEEDBACK: UserFeedbackPayload,
    SourceType.INTERVIEW_TRANSCRIPT: InterviewTranscriptPayload,
    SourceType.AI_TRACE: AITracePayload,
    SourceType.EVAL_RESULT: EvalResultPayload,
    SourceType.FINOPS_COST: FinOpsCostPayload,
}


class SignalProvenance(StrictModel):
    connector: ShortText
    source_uri: Annotated[str, Field(min_length=1, max_length=2048)]
    checksum_sha256: Sha256


class ProductSignal(StrictModel):
    schema_version: Literal["1.0"]
    signal_id: UUID
    org_id: UUID
    source_type: SourceType
    source_event_id: ShortText
    occurred_at: datetime
    ingested_at: datetime
    session_id: ShortText
    user_ref: ShortText | None = None
    cohort_refs: Annotated[list[ShortText], Field(max_length=100)] = Field(default_factory=list)
    payload: SignalPayload
    provenance: SignalProvenance

    @field_validator("occurred_at", "ingested_at")
    @classmethod
    def require_utc_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a UTC offset")
        return value.astimezone(UTC)

    @field_validator("payload", mode="before")
    @classmethod
    def parse_discriminated_payload(cls, value: Any, info: Any) -> StrictModel:
        source_type = info.data.get("source_type")
        try:
            payload_type = _PAYLOAD_BY_SOURCE[SourceType(source_type)]
        except (KeyError, ValueError) as exc:
            raise ValueError("source_type must be valid before payload") from exc
        return payload_type.model_validate(value)

    @model_validator(mode="after")
    def enforce_source_and_skew(self) -> ProductSignal:
        expected = _PAYLOAD_BY_SOURCE[self.source_type]
        if not isinstance(self.payload, expected):
            raise ValueError(f"payload does not match source_type {self.source_type.value}")
        if self.occurred_at > self.ingested_at + timedelta(minutes=5):
            raise ValueError("occurred_at exceeds the allowed five-minute future skew")
        return self

    @property
    def canonical_json(self) -> str:
        return json.dumps(
            self.model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )


class EvidenceRef(StrictModel):
    signal_id: UUID
    relation: EvidenceRelation
    excerpt_hash: Sha256


class TargetMetric(StrictModel):
    name: ShortText
    baseline: FiniteDecimal
    target: FiniteDecimal
    window: ShortText


class ProviderMetadata(StrictModel):
    kind: ProviderKind
    model: ShortText | None = None
    template_version: ShortText


class Hypothesis(StrictModel):
    hypothesis_id: Annotated[str, Field(pattern=r"^HYP-[0-9]{6}$")]
    org_id: UUID
    problem_statement: LongText
    root_cause_evidence: Annotated[list[EvidenceRef], Field(min_length=1, max_length=1000)]
    target_metric: TargetMetric
    confidence: UnitDecimal
    assumptions: Annotated[list[LongText], Field(min_length=1, max_length=100)]
    status: HypothesisStatus
    provider: ProviderMetadata


class VariantMetrics(StrictModel):
    variant: VariantKind
    task_completion_rate: UnitDecimal
    agent_failure_rate: UnitDecimal
    cost_per_completed_task_usd: NonNegativeDecimal
    groundedness: UnitDecimal
    sample_size: Annotated[int, Field(gt=0)]
    display_task_completion_rate: str | None = None
    display_cost_per_completed_task_usd: str | None = None


class ArenaEvaluationResult(StrictModel):
    evaluation_id: UUID
    org_id: UUID
    dataset_version: ShortText
    rubric_version: ShortText
    metrics: Annotated[list[VariantMetrics], Field(min_length=3, max_length=3)]

    @model_validator(mode="after")
    def require_each_variant_once(self) -> ArenaEvaluationResult:
        if {metric.variant for metric in self.metrics} != set(VariantKind):
            raise ValueError("metrics must contain exactly one result for A, B, and C")
        return self


class DecisionDraft(StrictModel):
    org_id: UUID
    created_at: datetime
    evaluation_id: UUID
    verdict: Verdict
    selected_variant: VariantKind
    variant_dispositions: dict[VariantKind, Verdict]
    rationale: LongText
    rollout_percentage: Annotated[int, Field(ge=0, le=100)]
    approval_required: bool
    fallback_variant: VariantKind | None = None
    evidence_references: Annotated[list[UUID], Field(min_length=1, max_length=1000)]
    kill_condition: LongText

    @field_validator("created_at")
    @classmethod
    def normalize_created_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must include a UTC offset")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def require_all_dispositions(self) -> DecisionDraft:
        if set(self.variant_dispositions) != set(VariantKind):
            raise ValueError("variant_dispositions must contain A, B, and C")
        return self

    @property
    def canonical_json(self) -> str:
        return json.dumps(
            self.model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )


class DecisionRecord(DecisionDraft):
    decision_id: Annotated[str, Field(pattern=r"^DEC-[0-9]{6}$")]
    previous_hash: Sha256
    record_hash: Sha256
    canonical_hash_payload: str


class ChainVerification(StrictModel):
    valid: bool
    record_count: Annotated[int, Field(ge=0)]
    error: str | None = None


class RedactionResult(StrictModel):
    text: Annotated[str, Field(max_length=10_000)]
    redaction_types: list[ShortText]


class FlightEvent(StrictModel):
    org_id: UUID
    correlation_id: ShortText
    sequence: Annotated[int, Field(ge=1)]
    stage: ShortText
    occurred_at: datetime
    safe_message: Annotated[str, Field(max_length=10_000)]
    run_id: ShortText | None = None
    duration_ms: NonNegativeDecimal | None = None
    cost_usd: NonNegativeDecimal | None = None
    state: ShortText | None = None

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a UTC offset")
        return value.astimezone(UTC)


class ExecutionArtifact(StrictModel):
    kind: ShortText
    path: Path
    checksum_sha256: Sha256 | None = None


class ExecutionManifest(StrictModel):
    package_id: UUID
    decision_id: Annotated[str, Field(pattern=r"^DEC-[0-9]{6}$")]
    artifacts: Annotated[list[ExecutionArtifact], Field(min_length=1, max_length=100)]
    manifest_path: Path


class ExecutionPackage(ExecutionManifest):
    """A materialized, traceable set of local execution artifacts."""


class GoldenPathResult(StrictModel):
    """Stable aggregate returned by the credential-free demonstration workflow."""

    metrics: dict[str, Any]
    decision: DecisionRecord
    execution_package: ExecutionPackage
    provider_network_calls: Annotated[int, Field(ge=0)]
    external_mutations: list[str]
    ingested_signal_ids: list[UUID]
    hypothesis_evidence_signal_ids: list[UUID]
    ledger_chain_verified: bool
    canonical_result: str
    ledger_record_count: Annotated[int, Field(ge=0)]


def reject_non_finite_number(value: float) -> float:
    """Reusable validator for boundary models that intentionally expose floats."""
    if not math.isfinite(value):
        raise ValueError("number must be finite")
    return value
