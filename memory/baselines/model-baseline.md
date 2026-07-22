# Model Baseline

## Deterministic evaluation baseline — 2026-07-22

- Dataset: `demo-ai-assistant-v1`, seed `20260722`, 890 synthetic records.
- Provider: deterministic offline structured provider; zero network calls.
- Rubric: `arena-v1`; same 90 eval rows, 30 per variant.
- Completion: A 0.76, B 0.84, C 0.92; A-to-C gain 16 percentage points.
- C agent failure: 0.04; cost/completed task: A $0.08, B $0.14, C $0.39.
- Decision: `ITERATE`, selected C, 5% approval-gated rollout, fallback B.
- Interpretation: controlled fixture assertion for deterministic plumbing and policy only; not model or product superiority evidence.
