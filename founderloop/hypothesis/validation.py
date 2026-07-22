"""Hypothesis citation and tenant validation."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from typing import Any

from founderloop.domain.models import Hypothesis

_CAUSAL_CERTAINTY = re.compile(
    r"\b(?:prove[sd]?|definitively|certainly|guarantee[sd]?|directly\s+causes?|causes?)\b",
    re.IGNORECASE,
)


def _field(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _normalize_claim(value: str) -> str:
    return " ".join(value.casefold().split())


def validate_hypothesis(
    hypothesis: Mapping[str, Any] | Any,
    *,
    evidence_index: Mapping[str, Any],
) -> Hypothesis:
    """Validate tenant scope, citation hashes, and claim-to-evidence attribution."""

    org_id = str(_field(hypothesis, "org_id", ""))
    references = list(_field(hypothesis, "root_cause_evidence", []) or [])
    if not references:
        raise ValueError("hypothesis requires at least one evidence reference")
    supporting_excerpts: list[str] = []
    for reference in references:
        signal_id = str(_field(reference, "signal_id", ""))
        evidence = evidence_index.get(signal_id)
        if evidence is None:
            raise ValueError(f"evidence signal does not exist: {signal_id}")
        if isinstance(evidence, Mapping):
            evidence_org = _field(evidence, "org_id", "")
            excerpt = str(_field(evidence, "excerpt", ""))
        else:
            evidence_org = evidence
            excerpt = ""
        if str(evidence_org) != org_id:
            raise ValueError(f"evidence signal belongs to another organization: {signal_id}")

        if not excerpt:
            raise ValueError(f"evidence excerpt is unavailable for attribution: {signal_id}")
        expected_hash = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        if str(_field(reference, "excerpt_hash", "")) != expected_hash:
            raise ValueError(f"evidence excerpt hash does not match: {signal_id}")
        if str(_field(reference, "relation", "")) == "SUPPORTS":
            supporting_excerpts.append(excerpt)

    problem_statement = str(_field(hypothesis, "problem_statement", ""))
    if _CAUSAL_CERTAINTY.search(problem_statement):
        raise ValueError("hypothesis problem statement must not assert causal certainty")
    normalized_problem = _normalize_claim(problem_statement)
    grounded = any(
        normalized_problem == _normalize_claim(excerpt.strip()[:500])
        for excerpt in supporting_excerpts
    )
    if not grounded:
        raise ValueError("hypothesis problem statement is not attributed to supporting evidence")

    return Hypothesis.model_validate(hypothesis)
