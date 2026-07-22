"""Small helpers for expressing the Phase 1 public Python contracts.

Imports are deliberately lazy: Phase 2 must collect a useful red test suite before
the implementation package exists. Missing contract modules therefore fail at test
execution rather than hiding the remainder of the suite during collection.
"""

from __future__ import annotations

import importlib
from enum import Enum
from typing import Any


def symbol(module: str, name: str) -> Any:
    return getattr(importlib.import_module(module), name)


def value(item: Any) -> Any:
    return item.value if isinstance(item, Enum) else item


def field(item: Any, name: str) -> Any:
    if isinstance(item, dict):
        return item[name]
    return getattr(item, name)


def validate(model: Any, payload: dict[str, Any]) -> Any:
    validator = getattr(model, "model_validate", None)
    if validator is None:
        return model(**payload)
    return validator(payload)
