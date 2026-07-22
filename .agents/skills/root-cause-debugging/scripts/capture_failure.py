from __future__ import annotations
import argparse
import json
import subprocess
import time
from pathlib import Path

def main() -> int:
    parser = argparse.ArgumentParser(description="Run a command and capture reproducible failure evidence.")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    parser.add_argument("--out", default=".codex/state/failure-capture.json")
    args = parser.parse_args()
    if not args.command:
        parser.error("Provide a command after --")

    started = time.time()
    proc = subprocess.run(args.command, capture_output=True, text=True)
    payload = {
        "command": args.command,
        "returncode": proc.returncode,
        "duration_seconds": round(time.time() - started, 3),
        "stdout_tail": proc.stdout[-12000:],
        "stderr_tail": proc.stderr[-12000:],
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(out)
    return proc.returncode

if __name__ == "__main__":
    raise SystemExit(main())
