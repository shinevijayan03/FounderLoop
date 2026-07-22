# Test Baseline

## Phase 2 expected-red baseline — 2026-07-22

- Interpreter: `.venv\Scripts\python.exe` (Python 3.12 project-local virtual environment).
- Command: `.venv\Scripts\python.exe -m pytest -q`
- Result: expected failure, `80 failed, 6 errors, 1 warning in 6.56s`.
- Causal layer: the test contracts exist before the `founderloop` and `apps.api` implementation packages. Failures are `ModuleNotFoundError` at lazy contract imports; the six setup errors are API fixture imports for the absent API package.
- Test-infrastructure defect repaired before recording this baseline: `evals/conftest.py` now exposes the shared signal and metrics fixtures, reducing unrelated fixture errors from two to zero.
- Scope: 86 collected cases across signals, graph/hypotheses, arena/evaluation/decision rules, SQLite ledger, execution packages, telemetry/redaction, API contracts, offline golden path, deterministic repeatability, and judge recovery.

This is a TDD baseline, not evidence that implemented behavior is broken. The completion baseline must replace it only after the functional modules exist and all cases pass.

## Phase 6 completion baseline — 2026-07-22

- Command: `.venv\Scripts\python.exe -m pytest -q`
- Result after release-review repairs: `103 passed in 89.30s`, no warnings.
- Web: 10/10 Vitest/Testing Library/axe cases pass; lint, strict typecheck, and seven-route build pass.
- Coverage: 85.82% branch-inclusive aggregate; 90.3% Python line coverage.
- Regression additions after independent review cover atomic idempotency, restart-stable
  workflow replay, global/batch/transcript request bounds, tenant/role rejection, dataset
  recomputation/tamper, explicit fixture provenance, claim attribution/injection handling,
  storage-boundary redaction, fail-closed decision reads, cross-process single-writer
  refusal, and Windows SQLite handle release across every application registry.
