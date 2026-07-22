"""Transport-neutral request and result objects used by application ports."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import Field, JsonValue

from founderloop.domain.enums import SourceType
from founderloop.domain.models import ProductSignal, ShortText, StrictModel

T = TypeVar("T")


class StructuredRequest(StrictModel):
    operation: ShortText
    template_version: ShortText
    payload: dict[str, JsonValue]
    schema_name: ShortText | None = None


class ProviderResult(StrictModel, Generic[T]):
    output: T
    canonical_json: str
    provider: str
    template_version: str
    network_used: bool = False


class SignalQuery(StrictModel):
    source_type: SourceType | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class SignalPage(StrictModel):
    items: list[ProductSignal]
    total: int = Field(ge=0)
