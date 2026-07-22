# FounderLoop Verification and Validation Report

## Release candidate

- Date: 2026-07-22 (Asia/Calcutta)
- Runtime: Windows 11, Python 3.12.7, Node.js 24.12, npm 11.6.2
- Mode: deterministic offline provider, synthetic dataset seed `20260722`
- Dataset: `demo-ai-assistant-v1`, 890 records across six payload files
- Evidence boundary: contract, plumbing, safety-rule, and deterministic-demo evidence only
- Verified implementation commit: `9e43160` (`main`); public repository:
  `https://github.com/shinevijayan03/FounderLoop`. The following handoff-only commit does
  not change runtime code.

## Result summary

| Area | Result | Evidence |
|---|---|---|
| Phase 1 document contract | PASS | `python scripts/validate_phase1_docs.py`: 10/10 artifacts |
| Implemented Python unit/integration/security/eval subset | PASS | `pytest -q`: 103/103, no warnings |
| Python combined coverage | PASS at configured project floor | branch-inclusive 85.82%; line coverage 90.3% |
| Python lint/format/types | PASS | Ruff 67 files; strict mypy 49 source files plus benchmark |
| Web component/a11y tests | PASS | Vitest/Testing Library/axe 10/10 |
| Web lint/type/build | PASS | zero lint warnings; strict TypeScript; seven routes built |
| Live native API | PASS | live=200, ready=200; deterministic provider/verified ledger |
| Browser review smoke | PASS | five views over an API-served synthetic fixture plus dialog/list/drawer interactions; no console errors; not Playwright E2E |
| Golden replay | PASS | `DEC-000047`, one ledger record, verified chain, zero network/external mutation |
| Python security scans | PASS | Bandit no findings; pip-audit no known third-party vulnerabilities |
| Frontend dependency audit | FAIL for production release | Next 14.2.35 line has one high advisory family; breaking Next 16 remediation |
| Fixed-profile performance | PASS | all measured thresholds below |
| Python package build | PASS | sdist and wheel built |
| Six deterministic quality gates | PASS | 6 pass, 0 warn, 0 fail; performance, pip-audit, and build active |
| Container runtime | BLOCKED LOCALLY | Docker unavailable; definitions and CI image-build job added |

## Coverage

`pytest --cov=founderloop --cov=apps.api --cov-branch` measured 2,063 statements,
201 missed statements, 504 branches, and 85.82% combined coverage. Line coverage is
`(2063 - 201) / 2063 = 90.3%`. The project floor of 85% passes. The stricter SMART
target of 90% changed-code branch coverage is not claimed for this all-new repository.

## Performance baseline

Command: `.venv\Scripts\python.exe scripts/benchmark_reference.py`.
Warm-up was excluded. API timings use in-process FastAPI TestClient wall time; RSS was
sampled every 10 ms. Machine: Windows 11, 8 logical CPUs, Python 3.12.7.

| Workload | Sample | Result | Threshold | Status |
|---|---:|---:|---:|---|
| Single signal POST | 1,000 | p50 48.080 ms; p95 64.458 ms; 0% errors | p95 <750 ms; errors <1% | PASS |
| Page read at 10,000 rows | 100, page 200 | p50 26.338 ms; p95 40.557 ms | p95 <500 ms | PASS |
| Golden path | 890 input records | 16.083 s; 136,904,704-byte peak RSS | <120 s; <1 GB | PASS |

The first benchmark run found that read-only decision-ledger operations left SQLite
handles open on Windows. Explicit close ownership was applied to the repositories,
idempotency registry, workflow registry, and verified ledger reader. Windows rename-lock
regressions now cover all of those application paths; the identical workload then passed
and cleaned up successfully.

## Golden-path V&V

- Fixture counts, versions, labels, SHA-256 checksums, organization scope, natural keys,
  120/120 trace-to-billing joins, per-trace cost equality, and aggregate cost are checked.
- Telemetry records recompute +31% activation, +18% WAU, -12 points W4 retention,
  -8 points satisfaction, and +37% cost; manifest-only trust is rejected.
- Eval rows recompute A/B/C completion at 76/84/92%, C failure at 4%, C cost at $0.39,
  and A-to-C gain at 16 percentage points.
- Decision policy produces `ITERATE`, selected Variant C, 5% rollout, approval required,
  and Variant B fallback. The record is `DEC-000047` with a verified SHA-256 chain.
- Seven redacted flight events and four path-confined execution artifacts are produced.
- Replay preserves one decision, byte-equivalent canonical output, zero provider network
  calls, and zero external mutations.

## Security disposition

Backend boundaries include strict unknown-field rejection, organization and development
role enforcement, atomic idempotency claims, an 8 MiB ASGI-wide request ceiling,
100-item batch and bounded transcript limits, storage-boundary redaction, parameterized
SQL, a cross-process single-writer lock, safe artifact paths, immutable ledger triggers,
fail-closed chain verification, loopback-only Compose ports, and offline provider mode.

## System-case traceability

`SYSTEM_TEST_CASES.md` is the stable full contract; passing pytest instances are not
treated as one-to-one proof of all contract IDs. This release has the following explicit
disposition.

| Disposition | Contract IDs |
|---|---|
| Automated PASS | `UT-SIG-001..004`; `IT-API-001..002`, `004..005`; `IT-DAT-001..003`; `UT-GRF-001..004`; `UT-HYP-001..003`; `AEV-HYP-001..003`; `UT-ARN-001..004`; `UT-EVL-001..004`; `AEV-JDG-001`; `UT-DEC-001..007`; `IT-LED-001..002`, `004..005`; `SEC-API-005`; `SEC-DAT-001`; `ST-E2E-003`; `PERF-001..003`; `OPS-004` |
| Partial automated/manual evidence | `IT-API-003`, `IT-API-010`; `SEC-API-002..004`; `CT-UI-002..004`, `006..007`; golden scenario portions of `ST-E2E-001..004` |
| Not run / explicitly deferred | `IT-GRF-001`; `AEV-JDG-002..003`; `IT-LED-003`; `OPS-LED-001`; `IT-API-006..009`; `SEC-API-001`, `006`; `SEC-DAT-002..003`; `SEC-AGT-001..004`; `CT-UI-001`, `005`, `008`; full `ST-E2E-001..006` browser automation; `PERF-004`; `OPS-001..003`, `005` |

The ten Vitest results comprise five interaction tests plus axe checks over five views.
They do not mean that all eight `CT-UI-*` contracts passed. The in-app browser smoke was
a rendered manual review, and the API endpoint intentionally labels its content as an
API-served synthetic fixture rather than current ledger state.

The frontend production release gate remains failed. The mandated Next.js 14.2.35
dependency is affected by current high-severity advisories; the available automated fix
upgrades to Next 16 and conflicts with the frozen Next 14 acceptance criterion. The web
surface is therefore approved only for local deterministic review, not an internet-facing
deployment.

## Deferred production requirements

- OIDC/JWT, SSO, and production RBAC (local development principal only).
- Worker-driven workflow state transitions and resumable SSE job events.
- Per-principal rate limits and durable quotas; the local release relies on loopback
  confinement plus global/body/field cardinality limits.
- Production connectors and all externally mutating actions.
- Docker image runtime, backup/restore, rollback, SBOM, and image scanning evidence.
- >=90% changed-code branch coverage and a full production E2E matrix.

These are explicit residual requirements, not hidden passes. See
`WHAT_WE_DID_NOT_BUILD.md` for the strategic boundary and `PHASE_STATUS.md` for release
state.
