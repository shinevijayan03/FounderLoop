from __future__ import annotations

import importlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MODULES = [
    "gate_01_scope_diff",
    "gate_02_code_quality",
    "gate_03_tests",
    "gate_04_security",
    "gate_05_performance_gpu",
    "gate_06_documentation_memory",
]


def main() -> int:
    results = []
    for module_name in MODULES:
        try:
            module = importlib.import_module(module_name)
            results.append(module.run())
        except Exception as exc:
            results.append(
                {
                    "gate": module_name,
                    "status": "fail",
                    "summary": f"Gate crashed: {type(exc).__name__}: {exc}",
                    "details": {},
                }
            )

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "results": results,
        "summary": {
            "pass": sum(r["status"] == "pass" for r in results),
            "warn": sum(r["status"] == "warn" for r in results),
            "fail": sum(r["status"] == "fail" for r in results),
        },
    }

    state = HERE.parent / "state"
    state.mkdir(parents=True, exist_ok=True)
    report_path = state / "latest-gate-report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 1 if report["summary"]["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
