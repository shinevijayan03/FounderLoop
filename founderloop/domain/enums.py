"""Closed vocabularies used by public FounderLoop contracts."""

from enum import StrEnum


class SourceType(StrEnum):
    TELEMETRY = "telemetry"
    USER_FEEDBACK = "user_feedback"
    INTERVIEW_TRANSCRIPT = "interview_transcript"
    AI_TRACE = "ai_trace"
    EVAL_RESULT = "eval_result"
    FINOPS_COST = "finops_cost"


class VariantKind(StrEnum):
    A = "A"
    B = "B"
    C = "C"


class Verdict(StrEnum):
    SHIP = "SHIP"
    ITERATE = "ITERATE"
    KILL = "KILL"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class HypothesisStatus(StrEnum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class EvidenceRelation(StrEnum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"


class ProviderKind(StrEnum):
    DETERMINISTIC = "deterministic"
    ANTHROPIC = "anthropic"
