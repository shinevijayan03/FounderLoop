"""Application-facing ports and their transport-neutral request models."""

from founderloop.ports.models import ProviderResult, SignalPage, SignalQuery, StructuredRequest
from founderloop.ports.protocols import SignalRepository, StructuredProvider

__all__ = [
    "ProviderResult",
    "SignalPage",
    "SignalQuery",
    "SignalRepository",
    "StructuredProvider",
    "StructuredRequest",
]
