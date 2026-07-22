# FounderLoop Functional Implementation Plan

## 1. Purpose and frozen contracts

This plan turns the Phase 1 contracts and the 86-case Phase 2 red suite into one dependency-ordered implementation. The v1 runtime is a local-first modular monolith: Pydantic domain models, SQLite/WAL authority, NetworkX projections, deterministic provider by default, FastAPI composition, and a Next.js 14.2.35 dashboard. External decisions are only `SHIP | ITERATE | KILL`; selection and per-variant dispositions are separate. Decision policy `DR-001` uses failure `> 0.05` to disqualify C and USD `0.20` as the inclusive ship ceiling.

Every slice below must pass its targeted tests before the next dependent slice is accepted. A slice may be developed in parallel only when its write scope and contracts do not overlap.

## 2. Dependency graph

```mermaid
flowchart LR
    D[Domain models and errors] --> S[Signals and SQLite ingestion]
    S --> G[Evidence Graph projection]
    G --> H[Hypothesis generation]
    H --> A[Prototype Arena A/B/C]
    A --> E[Deterministic and judge evals]
    E --> R[Decision rules]
    R --> L[Hash-chained ledger]
    L --> X[Execution packages]
    S --> F[Flight recorder]
    X --> O[Golden-path orchestration]
    F --> O
    O --> API[FastAPI]
    API --> WEB[Next.js integration]
```

## 3. Prioritized implementation slices

### Slice 0 — Package and policy foundation

Ownership: `founderloop/domain/`, shared package initializers, and public error types.

- Implement `founderloop/domain/models.py`: strict ProductSignal source payloads, provenance, hypothesis, arena evaluation, decision draft/record, execution manifest, and Golden Path result types.
- Implement `founderloop/domain/errors.py`: stable coded conflicts for signals, idempotency, ledger integrity, provider output, and unsafe paths.
- Use UTC-aware timestamps, finite Decimal-backed metrics, forbidden unknown fields, bounded text, and typed enums.
- Preserve the exact public symbol paths exercised through `tests/_contracts.py`.

Verification: signal model tests, arena/evaluation model construction, `ruff`, and `mypy` on the domain package.

Completion: malformed/unknown/unsafe data is rejected at the boundary without persistence; six source types validate; enum and Decimal boundaries match `DR-001`.

### Slice 1 — Signals engine and authoritative storage

Ownership: `founderloop/signals/`, `founderloop/adapters/sqlite/signal_repository.py`, and shared SQLite initialization helpers.

- Normalize timestamps to UTC and reject more than five minutes of future skew.
- Redact/pseudonymize sensitive fields before storage; retain provenance hashes and tenant scope.
- Create SQLite schema, WAL/foreign keys/busy timeout, indexes, and idempotent inserts.
- Replaying the same `(org_id, signal_id)` and canonical body returns the original row; a changed body raises `SignalConflictError` without mutation.

Verification: `tests/test_signals.py`, targeted repository concurrency/tenant checks, and security redaction cases.

Completion: ingestion is strict, idempotent, tenant-scoped, and auditable.

### Slice 2 — Evidence Graph and hypothesis engine

Ownership: `founderloop/evidence_graph/` and `founderloop/hypothesis/`.

- Project canonical signals into deterministic typed nodes and edges with evidence references.
- Link shared session/user/cohort observations and semantic scores strictly greater than 0.82; persist embedding model/version provenance.
- Detect metric anomalies with both supporting and contradictory qualitative evidence; never label correlation as causation.
- Generate `HYP-xxxxxx` hypotheses deterministically with hashed excerpts, assumptions, target metric, provider/template metadata, and same-tenant evidence validation.

Verification: `tests/test_graph_hypothesis.py` and ten-run byte-equivalence evaluation.

Completion: input order cannot change the canonical projection hash or deterministic hypothesis output.

### Slice 3 — Prototype Arena and evaluation

Ownership: `founderloop/prototype_arena/` and `founderloop/evals/`.

- Model exactly A, B, and C in canonical order.
- Enforce capability invariants: A has no tools; B proposes prefilled actions without invoking; C uses only allowlisted tools, explicit approval, step/time/cost limits, and fallback B.
- Implement raw metric objects that retain numerator, denominator, value, and unavailability reason.
- Implement a deterministic provider and `StructuredJudge` with strict schema/range validation and exactly two repair attempts; judge output remains advisory.
- Keep an optional Anthropic adapter behind the same provider port with bounded timeout/retry and lazy SDK import.

Verification: arena/metric tests plus `evals/test_judge_regression.py` and `evals/test_deterministic_repeatability.py`.

Completion: all offline evals are repeatable; model text cannot override deterministic safety or decision policy.

### Slice 4 — Decision engine and immutable ledger

Ownership: `founderloop/decision_engine/` and `founderloop/adapters/sqlite/decision_repository.py`.

- Implement the complete `DR-001` truth table using unrounded Decimal values and variant-name lookup rather than list order.
- When C failure is above 5% and B is viable, return overall `SHIP`/B and C disposition `KILL`; use overall `KILL` only when no variant is viable.
- Store decisions in per-organization sequence order with SHA-256 `previous_hash + canonical payload` chaining.
- Install SQLite triggers that deny update/delete. Serialize writers, enforce idempotency keys, verify the existing DB chain and Markdown projection before append, and regenerate `DECISIONS.md` by fsynced temporary file plus atomic replace.

Verification: decision boundary cases and all ledger integration/concurrency/tamper cases.

Completion: 20 concurrent appends yield contiguous unique IDs, a valid chain, and a byte-identical projection; tamper and conflicting replay fail closed.

### Slice 5 — Execution packages, flight recorder, and Golden Path

Ownership: `founderloop/execution/`, `founderloop/telemetry/`, `founderloop/application/`, `founderloop/demo.py`, and `datasets/demo_ai_assistant/`.

- Generate PRD, acceptance criteria, issue payloads, and rollout specification under an application-controlled root; reject traversal, absolute paths, Windows reserved names, and confusable filenames.
- Record causally ordered flight events containing safe summaries, correlation/run IDs, duration, cost, and state—never raw prompts, transcripts, identifiers, or credentials.
- Create the five required versioned synthetic datasets and an evaluation fixture for A=0.76, B=0.84, C=0.92, C failure=0.04, C cost=0.39.
- Orchestrate ingest → investigate → hypothesis → arena → eval → `ITERATE` C → ledger `DEC-000047` → execution package. Replays must be idempotent and perform no external network, GitHub issue creation, or deployment.

Verification: execution/telemetry security tests and `tests/test_golden_path.py` repeated three times.

Completion: every metric, hypothesis, decision, flight event, and artifact traces to existing synthetic evidence; the dataset is visibly labeled synthetic.

### Slice 6 — FastAPI application boundary

Ownership: `apps/api/`.

- Implement `create_app()` with `/health/live`, `/health/ready`, OpenAPI, versioned signals and demo/golden-path routes.
- Compose repositories from `FOUNDERLOOP_*` settings; deterministic mode disables egress.
- Require and persist `Idempotency-Key` for mutations, cap batch size at 100 before any write, enforce request limits and tenant scope, and return RFC 9457 problem details without leaking internals.
- Bind the documented local default and expose provider/database/ledger readiness separately.

Verification: `tests/test_api_contract.py`, OpenAPI snapshot/schema assertions, API input-security tests, and a live-process smoke check.

Completion: documented 2xx/4xx/409/422/503 behavior is stable; malformed input causes no partial durable state.

### Slice 7 — Next.js web integration

Ownership: `apps/web/`.

- Implement overview, evidence graph, arena, flight recorder, and decision ledger views using one typed data contract.
- The standalone UI uses a clearly labeled deterministic fixture; `FOUNDERLOOP_API_URL` enables live API data with explicit loading, empty, stale, partial, and retry states.
- Keep evidence selection, Investigate progression, arena comparison, causal timeline, and decision detail keyboard-accessible and responsive.

Verification: Vitest/Testing Library/axe suite at 100% pass, `npm run lint`, `npm run typecheck`, production build, and browser smoke against the live API.

Completion: all five required screens render and the Golden Path can be reviewed end-to-end with no hydration or console errors.

## 4. Cross-cutting verification and repair order

1. Run targeted tests for the slice being implemented.
2. Run `.venv\Scripts\python.exe -m pytest -q` after each dependency boundary turns green.
3. Run `ruff`, strict `mypy`, Bandit, dependency audits, UI lint/type/test/build, package build, and the offline Golden Path.
4. Run independent security and final-diff reviews; repair all material findings.
5. Configure `.codex/quality-gates.json` with explicit Windows-compatible commands and run all six gates with zero failures or warnings.

## 5. Migration, rollback, and stop conditions

- SQLite schema changes are forward-numbered and preceded by an online backup; rollback restores the database and matching code/lockfiles into a new verified directory. Decision rows are never rewritten during rollback.
- A future PostgreSQL/pgvector/Neo4j/Redis adapter must pass the same port contract suite and dual-read comparison before cutover; it is not part of v1.
- If Docker remains unavailable locally, validate Compose syntax and Dockerfiles statically and make Linux CI perform the image build/health smoke; report this as an environment verification limit.
- Stop only when requested behavior exists, all 86 Python/eval cases and all UI tests pass, the golden path is repeatable, security and final-diff reviews have no material open findings, packaging builds, and the deterministic repository gates pass.
