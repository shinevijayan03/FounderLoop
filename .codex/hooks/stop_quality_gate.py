from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

def root() -> Path:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL)
        return Path(out.strip()).resolve()
    except Exception:
        return Path.cwd().resolve()

def read_event() -> dict:
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}

def main() -> int:
    event = read_event()
    repo = root()
    runner = repo / ".codex" / "quality-gates" / "run_all.py"

    proc = subprocess.run([sys.executable, str(runner)], cwd=repo, capture_output=True, text=True)
    report_path = repo / ".codex" / "state" / "latest-gate-report.json"
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        report = {"summary": {"fail": 1}, "results": [], "runner_stderr": proc.stderr[-4000:]}

    failures = [r for r in report.get("results", []) if r.get("status") == "fail"]
    warnings = [r for r in report.get("results", []) if r.get("status") == "warn"]

    if failures and not event.get("stop_hook_active", False):
        compact = "; ".join(f'{r.get("gate")}: {r.get("summary")}' for r in failures[:6])
        payload = {
            "decision": "block",
            "reason": (
                "The deterministic completion gates failed. Repair these failures, rerun the relevant verification, "
                f"then attempt completion again. Gate failures: {compact}. "
                "Full report: .codex/state/latest-gate-report.json"
            )
        }
        print(json.dumps(payload))
        return 0

    if failures:
        # Prevent an infinite autonomous continuation loop. The gate report remains durable
        # and the agent is explicitly told that completion is blocked by unresolved evidence.
        payload = {
            "continue": True,
            "systemMessage": (
                "Quality gates are still failing after the automatic continuation pass. "
                "Do not claim successful completion. Report the unresolved gate failures and the path "
                ".codex/state/latest-gate-report.json."
            )
        }
        print(json.dumps(payload))
        return 0

    warning_text = "; ".join(f'{r.get("gate")}: {r.get("summary")}' for r in warnings[:6])
    payload = {
        "continue": True,
        "systemMessage": (
            "All hard completion gates passed."
            + (f" Advisory warnings remain: {warning_text}" if warning_text else "")
        ),
        "suppressOutput": False
    }
    print(json.dumps(payload))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
