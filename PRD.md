# FounderLoop v1 Product Requirements

## Objective

Deliver a credential-free, deterministic reference system that converts versioned product
signals into an evidence-bound hypothesis, an A/B/C prototype comparison, a policy-based
decision, an immutable ledger record, a causal flight trace, and a safe local execution
package.

## Users

- Technical founder reviewing an AI feature tradeoff.
- Product or engineering lead investigating conflicting product signals.
- Evaluator auditing whether a decision is supported by its evidence and rules.

## Functional requirements

### Signals and evidence

- Accept six strict signal families with organization ownership and canonical identities.
- Reject malformed, non-finite, future-skewed, cross-tenant, or conflicting records.
- Store signals idempotently in SQLite/WAL and build a deterministic NetworkX projection.
- Preserve the signal identifiers cited by every hypothesis.

### Hypothesis and Arena

- Generate a structured `HYP-xxxxxx` record only from supplied evidence.
- Create exactly three comparable variants: A prompt-only, B guided, and C bounded-agent.
- Require approval and explicit limits for Variant C.
- Evaluate all variants on the same dataset and rubric version.

### Decisions and execution

- Produce an overall `SHIP`, `ITERATE`, or `KILL` verdict and a separate selected variant.
- Apply the canonical $0.20 completed-task cost and 5% agent-failure thresholds.
- Persist a tenant-scoped SHA-256 decision chain and update `DECISIONS.md` atomically.
- Build only path-confined PRD, acceptance-criteria, issue-draft, and rollout artifacts.
- Perform no external mutation in deterministic demo mode.

### Product interface

- Provide dashboard, evidence, Arena, recorder, and decision-ledger views.
- Support keyboard interaction and have no serious/critical automated accessibility issue.
- Expose live/readiness health, versioned signal routes, workflow routes, and a demo snapshot.
- Fall back to a clearly labeled synthetic fixture when the live aggregate route is absent.

## Non-functional requirements

- Python 3.11+ and Node.js 20.9+.
- Offline deterministic replay with seed `20260722`.
- Strict Pydantic request validation and RFC 9457-style problem responses.
- Bounded batch ingestion, printable idempotency keys, redaction before telemetry storage,
  and safe relative execution-package paths.
- Tests-first delivery with unit, integration, E2E, security, and eval regression cases.
- Local startup through native processes or Docker Compose.

## Acceptance scenario

Given `datasets/demo_ai_assistant`, the golden path must:

1. validate checksums and ingest the fixture;
2. cite exactly 13 context-switching feedback records in its hypothesis;
3. report A/B/C completion as 76/84/92 percent and A-to-C gain as 16 points;
4. select Variant C with `ITERATE`, 5% rollout, approval required, and B fallback;
5. create `DEC-000047`, verify a one-record ledger chain, and produce four local artifacts;
6. replay without a second decision, network call, or external mutation;
7. return byte-equivalent canonical results for the frozen seed and state.

## Release boundary

The v1 reference does not include real SaaS connectors, production authentication,
PostgreSQL/pgvector, Neo4j, distributed workers, deployment mutation, or unattended agent
actions. The mandated Next.js 14 dependency also has an unresolved production advisory;
the web interface must remain local/non-public until an upgrade is requalified.
