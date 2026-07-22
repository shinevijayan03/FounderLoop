"""Validate FounderLoop Phase 1 planning artifacts against auditable criteria."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DocumentRule:
    path: str
    required_terms: tuple[str, ...]
    min_words: int = 250


RULES = (
    DocumentRule(
        "IMPLEMENTATION_PLAN.md",
        ("phase", "dependency", "verification", "risk", "acceptance"),
    ),
    DocumentRule(
        "DATASOURCE_PLAN.md",
        ("schema", "provenance", "synthetic", "validation", "privacy"),
    ),
    DocumentRule(
        "ARCHITECTURE.md",
        ("mermaid", "data flow", "security", "observability", "failure"),
    ),
    DocumentRule(
        "SOFTWARE_DESIGN_DOCUMENT.md",
        ("fastapi", "pydantic", "endpoint", "contract", "class"),
    ),
    DocumentRule(
        "TEST_STRATEGY_AND_PLAN.md",
        ("unit", "integration", "end-to-end", "security", "deterministic"),
    ),
    DocumentRule(
        "UI_DESIGN_AND_INFORMATION_ARCHITECTURE.md",
        ("wireframe", "component", "accessibility", "responsive", "navigation"),
    ),
    DocumentRule(
        "SYSTEM_TEST_CASES.md",
        ("test id", "precondition", "expected", "edge", "threshold"),
    ),
    DocumentRule(
        "DEPLOYMENT_PLAN.md",
        ("docker", "ci/cd", "environment", "rollback", "health"),
    ),
    DocumentRule(
        "USAGE_DOCUMENTATION.md",
        ("quickstart", "api", "web", "test", "troubleshoot"),
    ),
    DocumentRule(
        "SMART_EVALUATION_CRITERIA.md",
        ("specific", "measurable", "achievable", "relevant", "time-bound"),
    ),
)


def word_count(text: str) -> int:
    """Return a stable Markdown-friendly word count."""

    return len(re.findall(r"\b[\w./$%-]+\b", text))


def validate() -> list[str]:
    """Return all validation failures without stopping at the first error."""

    failures: list[str] = []
    for rule in RULES:
        path = ROOT / rule.path
        if not path.is_file():
            failures.append(f"{rule.path}: missing")
            continue

        text = path.read_text(encoding="utf-8")
        normalized = text.casefold()
        count = word_count(text)
        if count < rule.min_words:
            failures.append(f"{rule.path}: {count} words is below minimum {rule.min_words}")

        missing_terms = [term for term in rule.required_terms if term not in normalized]
        if missing_terms:
            failures.append(f"{rule.path}: missing required concepts {', '.join(missing_terms)}")

        if not re.search(r"^#\s+\S", text, flags=re.MULTILINE):
            failures.append(f"{rule.path}: missing level-one title")

    criteria_path = ROOT / "SMART_EVALUATION_CRITERIA.md"
    if criteria_path.is_file():
        criteria = criteria_path.read_text(encoding="utf-8")
        referenced = {match.casefold() for match in re.findall(r"[A-Z][A-Z0-9_]+\.md", criteria)}
        expected = {rule.path.casefold() for rule in RULES if rule.path != criteria_path.name}
        omitted = sorted(expected - referenced)
        if omitted:
            failures.append(
                "SMART_EVALUATION_CRITERIA.md: criteria matrix omits " + ", ".join(omitted)
            )

    return failures


def main() -> int:
    failures = validate()
    if failures:
        print("Phase 1 documentation gate: FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print(f"Phase 1 documentation gate: PASS ({len(RULES)} artifacts validated)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
