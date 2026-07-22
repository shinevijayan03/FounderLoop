#!/usr/bin/env bash
set -euo pipefail

echo "Bootstrapping Codex L5 autonomous organization..."
command -v git >/dev/null || { echo "git is required"; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }

mkdir -p .codex/state
python3 scripts/validate-autonomous-org.py

echo
echo "Next:"
echo "1. Edit .codex/quality-gates.json with your canonical project commands."
echo "2. Start Codex from this repository and trust the project."
echo "3. Open /hooks and trust the repository hooks."
echo "4. Run: python3 scripts/run-quality-gates.py"
