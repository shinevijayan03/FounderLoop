from __future__ import annotations
import json
import sys

def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except Exception:
        event = {}

    message = (event.get("last_assistant_message") or "").strip()
    agent_type = event.get("agent_type", "subagent")

    # Keep this deliberately lightweight: require evidence-oriented completion language
    # for custom project agents, but allow one retry only.
    evidence_markers = ("evidence", "file", "test", "command", "finding", "verified", "risk")
    has_marker = any(x in message.lower() for x in evidence_markers)

    if message and not has_marker and not event.get("stop_hook_active", False):
        print(json.dumps({
            "decision": "block",
            "reason": (
                f"Before finishing as {agent_type}, return a compact evidence-backed handoff: "
                "findings, concrete file/symbol/test/command evidence, recommended action, and unresolved risks."
            )
        }))
        return 0

    print(json.dumps({"continue": True}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
