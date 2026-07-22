---
name: root-cause-debugging
description: Diagnose reproducible failures and regressions by finding the causal layer before patching. Use for failing tests, runtime errors, integration defects, and hard-to-explain behavior.
---

# Procedure
1. Reproduce or capture the exact failure.
2. Minimize the failing case.
3. Generate competing hypotheses.
4. Use evidence to eliminate hypotheses.
5. Identify the earliest causal defect.
6. Add or strengthen a regression test.
7. Apply the smallest causal fix.
8. Re-run targeted verification and then relevant broader checks.

# Anti-patterns
No blind retries. No swallowing exceptions. No disabling valid tests to get green output.
