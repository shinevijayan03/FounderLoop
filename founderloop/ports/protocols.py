"""Dependency-inversion contracts implemented by FounderLoop adapters."""

from __future__ import annotations

from typing import Protocol, TypeVar
from uuid import UUID

from founderloop.domain.models import ProductSignal
from founderloop.ports.models import ProviderResult, SignalPage, SignalQuery, StructuredRequest

T = TypeVar("T")


class SignalRepository(Protocol):
    def add(self, signal: ProductSignal) -> tuple[ProductSignal, bool]: ...

    def list(self, org_id: UUID, query: SignalQuery | None = None) -> SignalPage: ...

    def count(self, org_id: UUID) -> int: ...


class StructuredProvider(Protocol):
    def generate(self, request: StructuredRequest) -> ProviderResult[object]: ...
