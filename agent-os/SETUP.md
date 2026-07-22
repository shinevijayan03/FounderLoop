# Setup Guide

## 1. Copy the organization into your repository
Extract the ZIP at the repository root so that `AGENTS.md`, `.codex/`, and `.agents/` sit beside your application code.

## 2. Keep your global Codex profile
This project `.codex/config.toml` intentionally does not override:
- model;
- approval policy;
- sandbox mode.

It inherits those settings from your global `~/.codex/config.toml`.

## 3. Trust the project
Project-local `.codex/` configuration, hooks, and rules require the project to be trusted.
Open Codex in the repository and accept/trust the project configuration when prompted.

## 4. Review and trust hooks
Run `/hooks` in Codex CLI/IDE where available.
Review the three repository hooks:
- SessionStart
- SubagentStop
- Stop

Codex records trust against the hook definition hash, so changed hooks may require review again.

## 5. Configure canonical project commands
Edit `.codex/quality-gates.json`.

Example Python:
```json
"code_quality": {
  "enabled": true,
  "hard": true,
  "commands": [
    "python -m ruff check .",
    "python -m mypy src"
  ],
  "auto_detect": false
},
"tests": {
  "enabled": true,
  "hard": true,
  "commands": [
    "python -m pytest -q"
  ],
  "auto_detect": false
}
```

Example TypeScript:
```json
"code_quality": {
  "enabled": true,
  "hard": true,
  "commands": [
    "npm run lint",
    "npm run typecheck"
  ],
  "auto_detect": false
},
"tests": {
  "enabled": true,
  "hard": true,
  "commands": [
    "npm test -- --runInBand",
    "npm run build"
  ],
  "auto_detect": false
}
```

## 6. Configure task-specific hard requirements
Before a GPU-critical or performance-critical task, set `.codex/state/task-requirements.json`.

GPU example:
```json
{
  "gpu_required": true,
  "performance_required": false,
  "security_sensitive": false,
  "docs_required": false
}
```

Performance example:
```json
{
  "gpu_required": true,
  "performance_required": true,
  "security_sensitive": false,
  "docs_required": true
}
```

Also configure a benchmark command in the `performance_gpu.commands` array.

## 7. Validate the installation
Windows:
```powershell
py -3 scripts/validate-autonomous-org.py
```

Linux/WSL:
```bash
python3 scripts/validate-autonomous-org.py
```

## 8. Dry-run the six gates
```bash
python scripts/run-quality-gates.py
```

Warnings for missing project-specific test/lint commands are expected before configuration.
Hard failures should be investigated.

## 9. Start Codex from the repository
Codex will automatically discover:
- `AGENTS.md`;
- `.agents/skills/`;
- `.codex/agents/`;
- trusted `.codex/hooks.json`;
- trusted `.codex/rules/`.

## 10. Example task
```text
Implement the requested feature end-to-end.
Use the autonomous organization defined in AGENTS.md.
Have explorer map the affected path, implementer own the patch,
test_engineer build regression coverage, and reviewer independently review the final diff.
Do not stop until the applicable quality gates pass.
```

## 11. Reset task requirements
After a special task, return flags in `.codex/state/task-requirements.json` to false unless they are permanent repository requirements.
