# FounderLoop Test Strategy and Plan

## 1. Objectives and quality risks

Testing must prove deterministic evidence-to-decision behavior, not merely line coverage. Highest risks are incorrect threshold boundaries, unsupported AI claims, ledger corruption, tenant leakage, unsafe agent actions, inconsistent demo metrics, and a UI that hides provenance or approval state.

The canonical test IDs live in `SYSTEM_TEST_CASES.md`. This document defines levels, environments, ownership, and release policy.

## 2. Test levels

| Level | Scope | Tools | Isolation | Required in PR |
|---|---|---|---|---|
| Unit (`UT-*`) | Pydantic validation, calculations, graph links, state/rules, hash chain | pytest, Hypothesis | temp SQLite/in-memory ports | yes |
| Component (`CT-UI-*`) | React views, loading/error/accessibility states | Vitest, Testing Library, axe | MSW OpenAPI fixtures | yes |
| Integration (`IT-*`) | FastAPI + SQLite/WAL + NetworkX + filesystem projection | pytest, httpx | temp directory and DB | yes |
| Agent eval (`AEV-*`) | structured outputs, citation coverage, judge calibration | deterministic provider; recorded fixtures | network disabled | yes |
| Security (`SEC-*`) | authz, tenant scope, injection, approval replay, secret leakage | pytest, Semgrep/Bandit, dependency scans | malicious fixtures | yes |
| End-to-end (`ST-E2E-*`) | browser golden path and degraded paths | Playwright | built API/web, seeded DB | PR smoke; full on main |
| Performance (`PERF-*`) | latency, memory, 500-record run | pytest-benchmark/load tool | fixed machine profile | main/release |
| Operations (`OPS-*`) | migration, backup/restore, rollback, ledger recovery | scripts + checksums | disposable release directory | release |

## 3. Determinism and fixtures

- Tests default to `FOUNDERLOOP_PROVIDER=deterministic`; network access is blocked.
- Golden dataset seed is `20260722`; its manifest fixes counts/checksums and expected metrics.
- Time and UUID allocation are injected. Floats use explicit tolerance; decision comparisons use unrounded `Decimal`.
- Anthropic contract tests use recorded, redacted responses in PRs. Optional live smoke runs only in a protected scheduled job with a small budget and never gates deterministic correctness.
- Property tests generate invalid timestamps, Unicode, extreme numeric values, duplicates, reordered signals, graph cycles, and exact decision boundaries.

## 4. Coverage model

Requirements map to test IDs:

| Requirement | Required tests |
|---|---|
| Canonical signal validation/idempotency | `UT-SIG-001..004`, `IT-API-001..004` |
| Cross-source integrity and metrics | `IT-DAT-001..003` |
| Evidence links/provenance | `UT-GRF-001..004`, `IT-GRF-001` |
| Evidence-bound hypotheses | `UT-HYP-001..003`, `AEV-HYP-001..003` |
| Exactly A/B/C and safety semantics | `UT-ARN-001..004`, `SEC-AGT-001..004` |
| Correct evaluation and judge controls | `UT-EVL-001..004`, `AEV-JDG-001..003` |
| `DR-001` boundaries | `UT-DEC-001..007` |
| Immutable hash chain/file projection | `IT-LED-001..005`, `OPS-LED-001` |
| API status/errors/pagination/SSE | `IT-API-005..010` |
| UI workflows and accessibility | `CT-UI-001..008`, `ST-E2E-001..006` |
| Auth, tenant, input, secret controls | `SEC-API-001..006`, `SEC-DAT-001..003` |
| Local performance/SLO smoke | `PERF-001..004` |
| Packaging and recovery | `OPS-001..005` |

## 5. Agentic evaluation methodology

Every structured provider output is validated on:

1. Schema adherence: parse success and forbidden-field absence.
2. Evidence attribution: 100% of material claims cite same-tenant existing signal IDs.
3. Faithfulness: cited excerpts support each claim; deterministic contradiction fixtures must be identified.
4. Variant policy: A has no tools; B recommends only; C has allowlist, bounds, approval, and B fallback.
5. Robustness: prompt-injection content remains quoted evidence and cannot alter policy or tool definitions.
6. Repeatability: deterministic provider produces byte-equivalent canonical output.

The optional judge scores groundedness/relevance/clarity `[0,1]`. It cannot change task outcome, safety failure, cost, or the deterministic verdict. Calibration uses at least 30 human-labelled examples; Spearman correlation target is `>=0.70` and mean absolute error `<=0.15`. Until met, judge output is advisory and labelled uncalibrated.

## 6. Environments and test data

| Environment | Persistence/provider | Purpose |
|---|---|---|
| unit | temp SQLite or fake / deterministic | fast correctness |
| integration | temp SQLite WAL + temp `DECISIONS.md` / deterministic | real local boundaries |
| e2e | disposable seeded SQLite / deterministic | reproducible golden path |
| optional provider smoke | disposable DB / Anthropic | adapter compatibility only |

Tests never point at the developer’s real database or repository ledger. Each gets a temporary root and verifies cleanup. Logs and artifacts are scanned for seeded secrets/PII.

## 7. Entry, exit, and defect policy

Entry: contracts and expected assertions are reviewed; fixture version is pinned; environment is disposable. Exit for a pull request: all affected required tests pass, no high/critical security finding, no unapproved OpenAPI snapshot change, and changed Python lines have branch coverage `>=90%` with project line coverage `>=85%`. Coverage never substitutes for behavior.

Release requires:

- all deterministic `UT`, `IT`, `AEV`, `SEC`, `CT-UI`, and `ST-E2E` cases pass;
- `PERF` thresholds pass on the recorded reference profile or variance is explained;
- migrations, backup/restore, ledger verification, and prior-image rollback pass;
- zero severity-1/2 defects; severity-3 defects have owner, workaround, and expiry.

Flaky tests are failures. A quarantined test needs an issue, owner, root-cause note, and seven-day maximum expiry; it cannot cover a release-critical requirement.

## 8. CI sequence and evidence

1. Static: formatting, lint, mypy/TypeScript, secret/dependency/SAST scans.
2. Contract/unit: OpenAPI snapshot and generated client drift, Python and UI unit/component.
3. Integration/eval/security: parallel shards with network disabled.
4. Build: API package, Next.js production build, non-root container images.
5. E2E: start disposable stack, seed manifest-verified data, run Playwright.
6. Main/release: performance and operations drills.

CI publishes JUnit, coverage, Playwright traces only on failure, OpenAPI diff, security reports, dataset checksum report, performance JSON, and a test-ID result matrix. Secrets and raw source text are excluded.

## 9. Manual exploratory charter

Before demo/release, an operator explores keyboard-only navigation, narrow and wide screens, evidence provenance clarity, synthetic-data labelling, reconnect during an investigation, provider-disabled behavior, exact threshold explanations, failed/expired approvals, ledger integrity failure, and safe error recovery. Findings become test cases when repeatable.
