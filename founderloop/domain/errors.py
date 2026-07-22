"""Coded domain failures safe to translate at application boundaries."""


class DomainError(RuntimeError):
    """Base class carrying a stable machine-readable code."""

    default_code = "DOMAIN_ERROR"

    def __init__(
        self, message: str = "domain operation failed", *, code: str | None = None
    ) -> None:
        super().__init__(message)
        self.code = code or self.default_code


class SignalConflictError(DomainError):
    default_code = "SIGNAL_CONFLICT"


class IdempotencyConflictError(DomainError):
    default_code = "IDEMPOTENCY_KEY_REUSED"


class LedgerIntegrityError(DomainError):
    default_code = "LEDGER_INTEGRITY_FAILURE"


class ProviderOutputError(DomainError):
    default_code = "PROVIDER_OUTPUT_INVALID"


class JudgeValidationError(ProviderOutputError):
    default_code = "JUDGE_SCHEMA_INVALID"


class UnsafeArtifactPathError(DomainError):
    default_code = "UNSAFE_ARTIFACT_PATH"
