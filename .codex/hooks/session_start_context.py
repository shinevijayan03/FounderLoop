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

def main() -> int:
    repo = root()
    context = []
    for rel in ("PHASE_STATUS.md", "CONTEXT_INDEX.md"):
        path = repo / rel
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="ignore")[:6000]
            context.append(f"--- {rel} ---\n{text}")
    payload = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                "This repository uses the L5 autonomous engineering organization. "
                "Read AGENTS.md and CODEX.md before material work.\n\n" + "\n\n".join(context)
            )
        }
    }
    print(json.dumps(payload))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
