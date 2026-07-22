---
name: bounded-engineering-loop
description: Execute a complete autonomous engineering loop for a non-trivial implementation, fix, or refactor: inspect, plan, patch, verify, independently review, repair, and stop.
---

# Loop
OBSERVE → HYPOTHESIZE → PLAN → PATCH → VERIFY → CRITIQUE → REPAIR → STOP.

# Rules
- Do not repeat failed actions without new evidence.
- Run narrow checks before expensive broad checks.
- Use subagents only for independent work.
- Keep unrelated files untouched.
- Review the final diff.
- Let the Stop hook enforce project quality gates.

# Definition of done
Requested behavior exists, applicable verification passes, material review findings are repaired, and the final diff is understood.
