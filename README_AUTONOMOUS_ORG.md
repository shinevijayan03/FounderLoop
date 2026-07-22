# Codex L5 Autonomous Engineering Organization

This package installs a repository-local autonomous engineering operating model for Codex.

## Included
- 8 project-scoped specialist agents
- 15 composable skills
- 6 executable quality gates
- deterministic Stop hook
- SubagentStop handoff hook
- SessionStart context hook
- project guardrail rules
- cross-platform Python gate runner
- Windows and Linux/WSL bootstrap scripts
- organization, workflow, memory, contract, and setup templates

## First action
Read `agent-os/SETUP.md`.

## Important
The project config inherits your global Codex model, approval, and sandbox settings.
The quality gate file must be customized with the canonical commands of the repository where you install this package.

## Validate
Windows:
`py -3 scripts/validate-autonomous-org.py`

Linux/WSL:
`python3 scripts/validate-autonomous-org.py`
