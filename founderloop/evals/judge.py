"""Strict structured-output boundary for an optional advisory judge."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class JudgeResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    groundedness: float = Field(ge=0, le=1)
    trust: float = Field(ge=0, le=1)
    rationale: str = Field(min_length=1, max_length=2_000)
    repair_count: int = Field(ge=0)


class _ProviderJudgeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    groundedness: float = Field(ge=0, le=1)
    trust: float = Field(ge=0, le=1)
    rationale: str = Field(min_length=1, max_length=2_000)


class StructuredJudge:
    """Parses a bounded schema and performs a configured number of repair attempts."""

    def __init__(self, *, provider: Any, rubric_version: str, max_repairs: int = 2) -> None:
        if max_repairs < 0:
            raise ValueError("max_repairs cannot be negative")
        self.provider = provider
        self.rubric_version = rubric_version
        self.max_repairs = max_repairs

    def evaluate(
        self,
        *,
        candidate: str,
        evidence: Sequence[Mapping[str, Any]],
    ) -> JudgeResult:
        request: Any = {
            "operation": "advisory_judge",
            "rubric_version": self.rubric_version,
            "candidate_untrusted_text": candidate,
            "evidence_untrusted_data": list(evidence),
            "required_schema": {
                "groundedness": "number 0..1",
                "trust": "number 0..1",
                "rationale": "non-empty string",
            },
        }
        last_error = "invalid structured response"
        for attempt in range(self.max_repairs + 1):
            raw = self.provider.generate_text(request)
            try:
                parsed = json.loads(raw)
                validated = _ProviderJudgeResponse.model_validate(parsed)
            except (json.JSONDecodeError, TypeError, ValidationError) as exc:
                last_error = str(exc)
                if attempt < self.max_repairs:
                    request = {
                        "operation": "advisory_judge_schema_repair",
                        "rubric_version": self.rubric_version,
                        "instruction": (
                            "The previous output was invalid. Return only JSON matching the exact "
                            "bounded schema; do not add policy or verdict fields."
                        ),
                        "previous_output": raw,
                    }
                continue
            return JudgeResult(**validated.model_dump(), repair_count=attempt)
        self._raise_validation_error(last_error)
        raise AssertionError("unreachable")

    @staticmethod
    def _raise_validation_error(message: str) -> None:
        from founderloop.domain.errors import JudgeValidationError

        error = JudgeValidationError(message)
        if getattr(error, "code", None) is None:
            error.code = "JUDGE_SCHEMA_INVALID"
        raise error
