"""Strict A/B/C capability policy contracts."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from founderloop.domain.enums import VariantKind

ALLOWED_AGENT_TOOLS = frozenset({"demo.create_draft"})


class PromptOnlyVariant(BaseModel):
    """A is text-only and has no execution capability."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal[VariantKind.A]
    mode: Literal["prompt_only"]
    tools: list[str] = Field(max_length=0)
    approval_required: Literal[False]


class GuidedVariant(BaseModel):
    """B may prefill reversible actions but cannot invoke tools."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal[VariantKind.B]
    mode: Literal["guided"]
    tools: list[str] = Field(max_length=0)
    approval_required: Literal[True]
    prefilled_actions: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_prefilled_actions(self) -> GuidedVariant:
        if len(set(self.prefilled_actions)) != len(self.prefilled_actions):
            raise ValueError("variant B prefilled actions must be unique")
        return self


class AgentLimits(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_steps: int = Field(gt=0, le=100)
    timeout_ms: int = Field(gt=0, le=120_000)
    max_cost_usd: Decimal = Field(gt=Decimal("0"), le=Decimal("100"))


class BoundedAgentVariant(BaseModel):
    """C is approval-gated and restricted to an explicit reversible allowlist."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal[VariantKind.C]
    mode: Literal["bounded_agent"]
    tools: list[str] = Field(min_length=1)
    approval_required: Literal[True]
    limits: AgentLimits
    fallback_variant: Literal[VariantKind.B]

    @model_validator(mode="after")
    def validate_tool_allowlist(self) -> BoundedAgentVariant:
        if len(set(self.tools)) != len(self.tools):
            raise ValueError("variant C tools must be unique")
        if any(tool not in ALLOWED_AGENT_TOOLS for tool in self.tools):
            raise ValueError("variant C tools must use the reversible demo allowlist")
        return self


VariantSpec = Annotated[
    PromptOnlyVariant | GuidedVariant | BoundedAgentVariant,
    Field(discriminator="kind"),
]


class ArenaSpec(BaseModel):
    """One canonical comparison containing exactly A, B, and C."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    arena_id: UUID
    org_id: UUID
    hypothesis_id: str = Field(pattern=r"^HYP-[0-9]{6}$")
    variants: list[VariantSpec] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_canonical_variants(self) -> ArenaSpec:
        if [variant.kind.value for variant in self.variants] != ["A", "B", "C"]:
            raise ValueError("arena variants must be exactly A, B, C in canonical order")
        return self
