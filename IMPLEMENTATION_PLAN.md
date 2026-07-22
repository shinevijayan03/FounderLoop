# FounderLoop Implementation Plan

## 1. Purpose and delivery contract

This plan turns the FounderLoop specification into a sequence of reviewable, testable increments. The dependency order is fixed:

`Signals -> Evidence Graph -> Hypothesis -> Prototype Arena -> Evaluation -> Decision -> Execution Package`

The web application consumes versioned API contracts and does not bypass backend services. A phase is complete only when its exit criteria and linked tests pass. Synthetic or mocked LLM results must be labelled; they are not evidence of live-provider readiness.

## 2. Invariants

- Python 3.11+, FastAPI, Pydantic v2; Next.js `14.2.35` App Router, TypeScript, Tailwind, Radix UI.
- SQLite in WAL mode is authoritative; NetworkX is the graph engine. A process-level writer lock enforces the local single-writer boundary.
- Bounded jobs run in the API process and persist state/events before execution. Restart reconciliation resumes or safely fails nonterminal work.
- Every persisted row has `org_id`; API authorization and repository queries enforce tenant isolation. OIDC is required outside loopback demo mode.
- The deterministic offline provider is the default; an optional Anthropic adapter uses the same typed contract.
- All times are UTC RFC 3339. IDs are server-generated UUIDs except display IDs (`HYP-000001`, `DEC-000001`).
- Decision records are immutable. Corrections append a superseding record; they never rewrite history.
- Irreversible Variant C actions require an unexpired approval from an authorized operator.
- The canonical decision threshold is cost per completed task `<= $0.20` and agent failure rate `<= 5%`; see `DR-001` in the design document.

## 3. Work packages

| WP | Scope | Primary artifacts | Entry | Exit evidence |
|---|---|---|---|---|
| WP-00 | Tooling and contracts | `pyproject.toml`, OpenAPI, shared schemas, web package | Phase 1 approved | Lint/type/test commands execute; schema fixtures validate |
| WP-01 | Signal ingestion | `founderloop/signals`, `/api/v1/signals*`, demo loaders | WP-00 | `UT-SIG-*`, `IT-API-001..004` pass; duplicate ingestion is idempotent |
| WP-02 | Evidence graph | NetworkX builder, SQLite snapshot adapter, query API | WP-01 | `UT-GRF-*`, `IT-GRF-*`; tenant and provenance checks pass |
| WP-03 | Hypotheses | anomaly detector, structured generator, prompt fixtures | WP-02 | `UT-HYP-*`, `AEV-HYP-*`; every claim cites evidence |
| WP-04 | Prototype arena | A/B/C generator, approval policy, experiment state machine | WP-03 | exactly three typed variants; `UT-ARN-*`, `SEC-AGT-*` pass |
| WP-05 | Evaluation | deterministic metrics, judge adapter, calibration set | WP-04 | `UT-EVL-*`, `AEV-JDG-*`; judge output cannot override hard gates |
| WP-06 | Decisions and ledger | rules, SQLite hash chain, atomic `DECISIONS.md` projection | WP-05 | `UT-DEC-*`, `IT-LED-*`; tamper and projection-failure tests pass |
| WP-07 | Execution packages | PRD/AC/issue/rollout builders, artifact store | WP-06 | package is traceable to decision and validates against schema |
| WP-08 | API orchestration | in-process bounded jobs, SSE, auth/RBAC, rate limiting | WP-01..07 | `IT-API-*`, `SEC-*`; reconnect/restart recovery works |
| WP-09 | Web dashboard | overview, evidence, arena, recorder, decisions | WP-08 stable contract | component and Playwright suites pass; accessibility checks pass |
| WP-10 | Deployment/operations | single-host Docker, CI, SQLite migrations/backups, runbooks | WP-00..09 | smoke, restore drill, second-writer refusal, rollback rehearsal |
| WP-11 | Golden path V&V | seeded demo, full system tests, SMART audit | WP-01..10 | `ST-E2E-001..006`, applicable SLOs, criteria matrix complete |

## 4. Construction steps

1. Create a monorepo with `founderloop/`, `apps/api/`, `apps/web/`, `tests/`, `evals/`, `datasets/`, `migrations/`, and `infra/`.
2. Define Pydantic domain models first and generate/check an OpenAPI snapshot. Generate TypeScript API types from that snapshot in CI.
3. Implement repository protocols and in-memory fakes; then SQLite/WAL adapters and numbered migrations. Persist NetworkX snapshots without making graph storage authoritative.
4. Implement signal validation, canonicalization, deduplication, and batch dead-letter reporting.
5. Build graph projection as a replayable derivative of canonical signals. Store evidence provenance and embedding model version.
6. Implement deterministic anomaly detection before adding model-backed qualitative synthesis.
7. Add the hypothesis provider interface with a deterministic offline implementation. Add the optional Anthropic adapter with timeouts, exponential backoff with jitter, cost limits, and at most two schema-repair attempts.
8. Generate exactly A/B/C variants. Validate Variant A has no tools, B only recommends/pre-fills, and C declares permissions, approval points, limits, and fallback.
9. Calculate deterministic metrics from raw outcomes. Run the LLM judge only for rubric dimensions that cannot be deterministic; preserve judge prompt/model/version.
10. Apply `DR-001`; append the canonical record to a SHA-256 hash chain in SQLite; render `DECISIONS.md` to a flushed temporary file and atomically replace it inside the same guarded operation. Fail closed on chain/projection mismatch.
11. Build execution-package artifacts only for `SHIP` and `ITERATE`; require human approval before external GitHub mutation.
12. Expose REST resources and persisted SSE job events. Add local loopback identity, optional OIDC JWT validation, RBAC, request IDs, tenant context, pagination, and RFC 9457 errors.
13. Build the dashboard against mocked OpenAPI handlers, then switch to the API. Maintain keyboard access and non-colour status cues.
14. Package a single API writer and web service in non-root containers, run migrations as a one-shot release task, and verify the durable local volume and exclusive writer lock.
15. Run the seeded golden path, adversarial cases, security checks, performance baselines, backup/restore, and SMART audit.

## 5. Verification ladder

1. Pre-commit: format, lint, secret scan, unit tests for changed modules.
2. Pull request: Python/TypeScript type checks, all unit/integration/component tests, OpenAPI diff, dependency and container scans.
3. Release candidate: migrations, API/Web smoke tests, Playwright golden path, SSE reconnect, tenant isolation, second-writer refusal, and performance smoke.
4. Release: image digest promotion, approval, single-host health, error budget, disk/WAL, and job-duration checks.
5. Post-release: verify telemetry, synthetic transaction, ledger append, and rollback readiness.

## 6. Risks and mitigations

| Risk | Control | Trigger/owner |
|---|---|---|
| LLM non-determinism or outage | provider interface, schema validation, recorded fixtures, bounded retries, fallback/manual state | 2 failed attempts or timeout; AI platform |
| Hallucinated evidence | evidence IDs required, citation coverage metric, unsupported claims reject hypothesis | coverage <100%; evaluation engine |
| Cross-tenant disclosure | org-scoped identity, mandatory repository predicate, negative integration tests | any violation blocks release; security |
| SQLite corruption/concurrent writers | WAL, foreign keys, exclusive writer lock, online backup and integrity checks | any lock/integrity failure blocks writes |
| Duplicate/reordered events | source idempotency key, unique constraint, event-time plus ingestion-time | duplicate/replay suite; signals owner |
| Concurrent ledger writes | transaction + outbox; append lock only in local renderer | concurrency test; decision owner |
| Cost runaway | per-job budget, provider timeout, token cap, circuit breaker | estimated/actual budget breach |
| UI overstates synthetic data | persistent `DEMO DATA` badge and provenance drawer | UI test; product owner |

## 7. Acceptance and definition of done

The implementation is complete only when requested behavior, tests in `SYSTEM_TEST_CASES.md`, deployment checks, and `SMART_EVALUATION_CRITERIA.md` are satisfied; the final diff is reviewed; known exclusions are documented; and no hard quality gate is waived without an owner, expiry, and compensating control.
