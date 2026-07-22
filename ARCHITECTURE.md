# FounderLoop Architecture

## 1. Context and chosen architecture

FounderLoop v1 is a local-first, tenant-scoped modular monolith. One FastAPI process owns synchronous APIs, bounded background jobs, and all writes. SQLite in WAL mode is authoritative, NetworkX provides deterministic graph projection/traversal, and Next.js `14.2.35` is the web application. A deterministic offline structured-output provider is the default; Anthropic is an optional adapter.

A process-level exclusive writer lock makes the single-writer boundary explicit. PostgreSQL/pgvector, Neo4j, Redis/Celery, Kafka, multi-region active/active, and unbounded agent swarms are deferred adapters. Protocol boundaries preserve a later migration path without pretending the v1 deployment is horizontally scalable.

## 2. System context

```mermaid
flowchart LR
    U[Product operator] -->|Investigates and approves| FL[FounderLoop]
    S[Product systems<br/>telemetry, feedback, traces, evals, FinOps] -->|HTTPS/OTLP or demo loader| FL
    FL -. future non-loopback identity boundary .-> IDP[OIDC provider — not implemented]
    FL -. optional schema-bound TLS .-> ANT[Anthropic]
    FL -. separately approved export .-> GH[GitHub]
```

## 3. Container view

```mermaid
flowchart TB
    U[Browser] -->|HTTP loopback only| W[Next.js 14.2.35 web]
    W -->|REST / SSE| API[FastAPI API]
    C[Connectors/loaders] -->|REST| API
    API -->|single-writer transactions| DB[(SQLite WAL)]
    API -->|project/query| NX[NetworkX graph]
    API -->|bounded in-process jobs| JOB[Job runner]
    JOB --> DB
    JOB --> NX
    JOB -->|default| DP[Deterministic provider]
    JOB -. optional schema-bound TLS .-> LLM[Anthropic]
    DB -->|atomic projection| LED[DECISIONS.md]
    API --> OT[OpenTelemetry collector]
    W --> OT
    JOB --> OT
    OT --> OBS[Metrics/logs/traces backend]
    API -. approved export .-> GH[GitHub]
```

The API never waits for a full investigation or arena run. It persists a job and event before starting bounded in-process work, returns `202`, then streams ordered status by SSE. The UI recovers by replay/polling. On restart, reconciliation deterministically resumes supported stages or marks interrupted stages retryable; it never invents success.

## 4. Module responsibilities and boundaries

| Module | Owns | May depend on | Must not do |
|---|---|---|---|
| `signals` | validation, normalization, idempotency | domain schema, signal repository | call LLMs or infer decisions |
| `evidence_graph` | projections, links, queries, anomaly candidates | canonical signals, embedding port | mutate source signals |
| `hypothesis` | evidence-bound structured hypotheses | graph query, LLM provider port | invent uncited evidence |
| `prototype_arena` | exactly A/B/C specifications and controls | hypothesis, LLM port, policy | execute irreversible actions |
| `experiments` | trial state machine and outcomes | arena, sandbox/tool ports | bypass approval policy |
| `evals` | deterministic metrics and judge rubric | outcomes, judge provider | override hard safety thresholds |
| `decision_engine` | `DR-001`, SQLite hash chain, atomic Markdown projection | evaluation results | edit prior decisions or treat the file as authority |
| `execution` | PRD/AC/issue/rollout artifacts | approved decision | publish externally without approval |
| `telemetry` | flight recorder and correlation | domain events | persist secrets/raw authorization |

Domain packages depend on protocols, not FastAPI, NetworkX, provider SDKs, or concrete databases. Adapter code lives under `founderloop/adapters` and application orchestration under `founderloop/application`. The deterministic and Anthropic providers implement the same `StructuredProvider` port.

## 5. End-to-end control and data flow

```mermaid
sequenceDiagram
    actor O as Operator
    participant UI as Web
    participant API as FastAPI
    participant J as In-process job runner
    participant S as Signals/Graph
    participant H as Hypothesis/Arena
    participant E as Eval/Decision
    participant DB as SQLite/WAL
    O->>UI: Start investigation
    UI->>API: POST /api/v1/investigations
    API->>DB: Create queued job (org scoped)
    API->>J: Schedule persisted job_id
    API-->>UI: 202 + job resource
    J->>S: Correlate canonical signals in NetworkX
    S->>DB: Persist graph/anomaly provenance
    J->>H: Generate hypothesis and A/B/C
    H->>DB: Persist structured outputs/versioning
    J->>E: Evaluate outcomes and apply DR-001
    E->>DB: Guarded append: hash chain + atomic projection
    API-->>UI: SSE ordered progress
    UI->>API: GET decision detail
    API-->>UI: Evidence, metrics, rationale, guardrails
```

Job states are `queued -> running -> succeeded | failed | cancelled`; arena states add `awaiting_approval`. Transitions are compare-and-set and idempotent. A retry uses the same job ID and increments `attempt`; terminal results cannot be replaced. Work is bounded by one local API process, explicit concurrency limits, and the exclusive writer lock.

## 6. Event contract

Internal events use:

```json
{
  "event_id": "uuid",
  "event_type": "decision.recorded.v1",
  "occurred_at": "2026-07-22T10:00:00Z",
  "org_id": "uuid",
  "correlation_id": "uuid",
  "causation_id": "uuid",
  "producer": "decision_engine",
  "schema_version": 1,
  "payload": {}
}
```

Events are inserted in the same SQLite transaction as their state change. The in-process dispatcher may deliver them at least once, so consumers deduplicate `event_id`. Per-job `sequence` provides ordered UI progress; global order is not promised. Payloads contain IDs and safe summaries, not raw interview text or prompts.

## 7. Decision and agent safety boundary

```text
Untrusted evidence -> validate/redact -> evidence-bounded prompt -> schema validation
        -> deterministic metric calculation -> hard safety/cost rules
        -> immutable proposal -> authorized human approval -> external action adapter
```

- Tool allowlists, argument schemas, time/token/cost caps, and sandbox scope are part of Variant C.
- Prompt text is untrusted data and cannot define tools, policies, tenant, or approval state.
- Approval tokens bind `org_id`, action digest, approver, expiry, and nonce; replay or digest mismatch fails closed.
- Provider output is never executed directly. It becomes a typed proposal validated by deterministic policy.
- Deterministic mode performs the complete golden path without network. When optional Anthropic is unavailable, ingestion, metrics, existing decisions, and UI browsing continue; generation jobs are retryable or can be rerun explicitly with the offline provider.
- Overall decisions use only `SHIP | ITERATE | KILL`, name `selected_variant`, and record a disposition for A, B, and C. Unsafe C plus viable B produces overall `SHIP`/B with C disposition `KILL`; overall `KILL` means no viable variant.

## 8. Security architecture

Loopback demo mode uses a configured development principal and must not bind externally.
Non-loopback mode is unsupported in this release because OIDC token validation is not
implemented. A future perimeter must validate signature, issuer, audience, expiry,
subject, organization, and role before external binding. Local roles are `viewer` (read),
`analyst` (investigate/evaluate), `operator` (approve bounded actions), and `admin`
(tenant configuration).

All implemented public inputs have an 8 MiB body ceiling and bounded fields/collections. Durable per-principal rate limits are a production requirement, not part of this loopback reference. Every repository method requires `org_id`; negative tenant tests provide defence against guessed identifiers. SQLite and generated artifacts live in an access-restricted data directory, and all writes are serialized. TLS and implemented OIDC are required before any non-loopback mode. Secrets come from runtime secret injection and supported patterns are redacted before persistence/logging. Egress is disabled in deterministic mode and otherwise allowlisted to identity, Anthropic, observability, and explicitly approved export endpoints.

Threats addressed include prompt injection, SSRF through tool arguments, confused-deputy approvals, path traversal in artifact names, CSV formula injection, replay/duplicate jobs, and denial of wallet. Concrete tests are `SEC-*` in `SYSTEM_TEST_CASES.md`.

## 9. Observability and SLOs

Every request/job has `trace_id`, `request_id`, `correlation_id`, `org_id` (hashed in shared telemetry), module, version, duration, outcome, and safe error code. Spans cover ingest, graph projection, provider call, evaluation, decision append/projection, job wait/run, and SSE delivery. Model spans record provider/model, prompt template version, token counts, latency, retries, and cost, but not content by default.

| SLI | Initial objective | Window |
|---|---:|---|
| Local API availability during scheduled demo | 99.5% | demo window |
| Read endpoint p95 | < 500 ms | 15 min and 30d |
| Single signal ingest p95 | < 750 ms | 15 min and 30d |
| 500-record demo investigation | < 120 s | per run |
| SSE event delivery lag p95 | < 2 s | 15 min |
| Oldest queued in-process job | < 60 s | 5 min |
| Decision append + projection success | 100% in deterministic suite | per release |

Alerts: readiness failure, error rate >2% for 10 minutes, job wait >60 seconds, SQLite busy/WAL or disk growth, provider circuit open, ledger/projection mismatch, security-denial anomaly, and cost budget breach.

## 10. Scaling, recovery, and consistency

- The web may be rebuilt independently, but API replicas are fixed at one. A second writer process must fail startup rather than risk corruption.
- SQLite/WAL is authoritative. NetworkX graph/aggregates are replayable projections and expose `projection_watermark`.
- A restart reconciles persisted nonterminal jobs and does not depend on a broker.
- The v1 local target is RPO 24 hours and RTO 4 hours using daily SQLite online backups and quarterly restore drills.
- Deployment uses backward-compatible migrations. The current job is drained or safely cancelled before release.

## 11. Failure modes and rollback

| Failure | Behavior | Recovery |
|---|---|---|
| Provider timeout/rate limit | bounded retry, circuit breaker, job `retryable` | replay after backoff or operator retry |
| Invalid structured output | max 2 repair attempts; no partial persist | fail with safe code and raw output quarantined/redacted |
| Graph projection lag | stale watermark in UI; deterministic signal views remain | replay projector |
| Interrupted in-process job | persisted stage remains nonterminal | restart reconciliation marks retryable/resumes safe stage |
| Second writer process | exclusive lock denied; readiness fails | stop duplicate; inspect integrity before retry |
| SQLite unavailable/corrupt | API 503/read-only where safe, no false success | preserve evidence; restore online backup; verify chain/projection |
| Ledger projection failure | DB append rolled back; prior file remains | repair filesystem then retry same idempotency key |
| Bad release | stop canary, promote previous digest | backward-compatible schema supports rollback |

## 12. Rejected alternatives

| Alternative | Reason rejected now | Revisit when |
|---|---|---|
| Independent microservices/Kafka | operational cost and distributed transactions exceed demo needs | sustained independent scaling/teams |
| PostgreSQL/pgvector or Neo4j now | operational cost exceeds local demo need; ports preserve migration | graph/data/concurrency exceeds measured limits |
| Redis/Celery now | broker/worker complexity is unnecessary for one bounded local writer | independent workload scaling is measured and required |
| Synchronous end-to-end API | cannot meet timeouts or recover provider failures | never for full investigation |
| Provider framework abstraction layer | hides control and adds non-determinism | only with measured multi-provider need |
| Automatic production deployment | violates explicit human oversight | not in current scope |

Migration keeps API/domain schemas stable: implement a deferred adapter behind its existing port, import and verify tenant counts/hash-chain material, compare shadow results, then switch during a write freeze with rollback to SQLite.
