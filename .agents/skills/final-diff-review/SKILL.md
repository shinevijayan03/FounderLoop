---
name: final-diff-review
description: Perform an independent final review of the complete Git diff before completion. Use after material code changes and before declaring success.
---

# Review checklist
1. Scope creep and unrelated changes.
2. Correctness and incomplete paths.
3. Error handling and cleanup.
4. State, concurrency, and ordering.
5. Security and secret exposure.
6. Performance regressions.
7. Test adequacy.
8. Documentation drift.
9. Generated junk or debug artifacts.

Lead with actionable findings. Ignore cosmetic preferences unless material.
