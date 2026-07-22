# FounderLoop Software Design Document

## 1. Design baseline

FounderLoop v1 is a local-first modular monolith:

- Python 3.11+, FastAPI, Pydantic v2, SQLite in WAL mode, NetworkX.
- Deterministic offline synthesis/judge provider by default; optional Anthropic adapter when explicitly configured.
- Next.js `14.2.35`, React, TypeScript, Tailwind CSS, Radix UI.
- One API process owns all SQLite writes. Multi-process writers and distributed workers are not supported in v1.
- PostgreSQL/pgvector, Neo4j, Redis/Celery, hosted object storage, and provider-specific observability backends are future adapters, not runtime dependencies.

The API base is `/api/v1`. JSON uses `snake_case`; timestamps are UTC RFC 3339; unknown request fields are rejected. Error responses use `application/problem+json` (RFC 9457).

## 2. Package layout and dependency rule

```text
founderloop/
  domain/                 # Pydantic value objects, enums, domain errors
  signals/                # ingest and normalization
  evidence_graph/         # NetworkX projection and queries
  hypothesis/             # evidence-bound generation
  prototype_arena/        # A/B/C specs and policy validation
  experiments/            # deterministic/offline trial runner
  evals/                  # metrics, rubric, optional judge
  decision_engine/        # DR-001 and immutable ledger
  execution/              # PRD/AC/issue/rollout artifacts
  telemetry/              # flight-recorder events
  application/            # use cases and job orchestration
  ports/                   # Protocol interfaces
  adapters/sqlite/        # authoritative repositories/migrations
  adapters/providers/     # deterministic and Anthropic providers
apps/api/                 # FastAPI routes/dependencies
apps/web/                 # Next.js 14.2.35 application
```

Domain and feature modules may import `domain` and `ports`; they must not import FastAPI, SQLite, NetworkX persistence details, Anthropic, or web code. Application services compose ports. Adapters implement ports.

## 3. Core types

```mermaid
classDiagram
    class ProductSignal {
      UUID signal_id
      UUID org_id
      SourceType source_type
      str source_event_id
      datetime occurred_at
      str session_id
      dict payload
    }
    class EvidenceRef { UUID signal_id; str excerpt_hash; str relation }
    class Hypothesis {
      UUID id
      str hypothesis_id
      str problem_statement
      EvidenceRef[] root_cause_evidence
      TargetMetric target_metric
      HypothesisStatus status
    }
    class ArenaSpec { UUID arena_id; VariantSpec[] variants }
    class VariantSpec { VariantKind kind; str description; Guardrail[] guardrails }
    class EvaluationResult { UUID evaluation_id; VariantMetrics[] metrics; str rubric_version }
    class DecisionRecord {
      str decision_id
      Verdict verdict
      VariantKind selected_variant
      dict variant_dispositions
      UUID evaluation_id
      str rationale
      str previous_hash
      str record_hash
    }
    class ExecutionPackage { UUID package_id; str decision_id; Artifact[] artifacts }
    ProductSignal "1..*" --> EvidenceRef
    EvidenceRef "1..*" --> Hypothesis
    Hypothesis "1" --> ArenaSpec
    ArenaSpec "1" --> "3" VariantSpec
    ArenaSpec --> EvaluationResult
    EvaluationResult --> DecisionRecord
    DecisionRecord --> ExecutionPackage
```

### Identifiers and enums

- Display IDs: `HYP-000001`, `DEC-000001`; internal and all other resource IDs are UUIDs.
- `SourceType`: `telemetry | user_feedback | interview_transcript | ai_trace | eval_result | finops_cost`.
- `VariantKind`: `A | B | C`.
- `Verdict`: `SHIP | ITERATE | KILL`; the chosen candidate is always the separate `selected_variant` field and every candidate has a disposition in `variant_dispositions`.
- `JobStatus`: `queued | running | awaiting_approval | succeeded | failed | cancelled`.

## 4. Port contracts

```python
class SignalRepository(Protocol):
    def add(self, signal: ProductSignal) -> tuple[ProductSignal, bool]: ...
    def list(self, org_id: UUID, query: SignalQuery) -> Page[ProductSignal]: ...

class GraphRepository(Protocol):
    def project(self, signals: Sequence[ProductSignal]) -> ProjectionResult: ...
    def subgraph(self, org_id: UUID, query: GraphQuery) -> EvidenceSubgraph: ...
    def anomalies(self, org_id: UUID) -> list[GraphAnomaly]: ...

class StructuredProvider(Protocol):
    def generate(self, request: StructuredRequest[T]) -> ProviderResult[T]: ...

class DecisionRepository(Protocol):
    def append(self, draft: DecisionDraft) -> DecisionRecord: ...
    def verify_chain(self, org_id: UUID) -> ChainVerification: ...

class ArtifactPublisher(Protocol):
    def publish(self, package: ExecutionPackage, approval: Approval) -> PublishResult: ...
```

The deterministic provider maps versioned fixture inputs to typed outputs without network access. The Anthropic adapter has explicit model, timeout, max-token, retry, and budget configuration; it returns the same typed `ProviderResult`. No module executes provider text.

## 5. SQLite schema and transactions

SQLite is opened with `PRAGMA journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`, and explicit transactions. A process-level write lock serializes writes. The application refuses a second writer lock at startup.

```sql
CREATE TABLE signals (
  org_id TEXT NOT NULL, signal_id TEXT NOT NULL, source_type TEXT NOT NULL,
  source_event_id TEXT NOT NULL, occurred_at TEXT NOT NULL, ingested_at TEXT NOT NULL,
  session_id TEXT NOT NULL, user_ref TEXT, payload_json TEXT NOT NULL,
  provenance_json TEXT NOT NULL,
  PRIMARY KEY (org_id, signal_id), UNIQUE (org_id, source_type, source_event_id)
);

CREATE TABLE decisions (
  decision_id TEXT PRIMARY KEY, org_id TEXT NOT NULL, created_at TEXT NOT NULL,
  evaluation_id TEXT NOT NULL, verdict TEXT NOT NULL CHECK(verdict IN ('SHIP','ITERATE','KILL')),
  selected_variant TEXT NOT NULL CHECK(selected_variant IN ('A','B','C')),
  record_json TEXT NOT NULL, previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL,
  UNIQUE (record_hash)
);
```

Other tables are `graph_snapshots`, `hypotheses`, `arenas`, `evaluation_runs`, `job_events`, `execution_packages`, and `approvals`. Every table includes `org_id`; repository methods require it. JSON is canonicalized as UTF-8 with sorted keys and no insignificant whitespace.

### Immutable ledger algorithm

1. Begin `IMMEDIATE` transaction under the process write lock.
2. Read the last global `record_hash`, or 64 zeroes for genesis.
3. Allocate the next globally unique `DEC-%06d` display ID.
4. Calculate `record_hash = SHA256(previous_hash_bytes || canonical_record_without_hash_fields)`.
5. Insert the decision; database triggers reject `UPDATE` and `DELETE` on `decisions`.
6. Render all decisions in chain order to a temporary file, flush and `fsync`, then atomically replace `DECISIONS.md` with `os.replace`.
7. Commit only after projection succeeds; on any failure roll back the row and leave the previous projection intact.

On startup and before append, verify the chain and compare the file projection. A mismatch is fail-closed for writes and surfaced as `LEDGER_INTEGRITY_FAILURE`. `DECISIONS.md` is a projection, not a second authority.

## 6. Domain JSON contracts

### Hypothesis

```json
{
  "hypothesis_id": "HYP-000047",
  "problem_statement": "Users receive answers but abandon execution after context switching.",
  "root_cause_evidence": [{"signal_id": "uuid", "relation": "SUPPORTS", "excerpt_hash": "sha256"}],
  "target_metric": {"name": "task_completion_rate", "baseline": 0.76, "target": 0.90, "window": "7d"},
  "confidence": 0.86,
  "assumptions": ["The demo cohort is comparable across variants"],
  "status": "proposed",
  "provider": {"kind": "deterministic", "model": null, "template_version": "hypothesis-v1"}
}
```

At least one evidence reference is required; all referenced signals must exist in the same organization. Confidence is `[0,1]` and is not interpreted as causal probability.

### Arena

```json
{
  "arena_id": "uuid",
  "hypothesis_id": "HYP-000047",
  "variants": [
    {"kind": "A", "mode": "prompt_only", "tools": [], "approval_required": false},
    {"kind": "B", "mode": "guided", "tools": [], "approval_required": true},
    {"kind": "C", "mode": "bounded_agent", "tools": ["demo.create_draft"], "approval_required": true,
     "limits": {"max_steps": 5, "timeout_ms": 5000, "max_cost_usd": 0.50}, "fallback_variant": "B"}
  ]
}
```

The array length is exactly three and each kind occurs once. A has no tools; B may prefill but not invoke; C may invoke only allowed reversible sandbox tools until approval.

### Evaluation and decision

```json
{
  "evaluation_id": "uuid",
  "metrics": [
    {"variant": "C", "task_completion_rate": 0.92, "agent_failure_rate": 0.04,
     "cost_per_completed_task_usd": 0.39, "groundedness": 0.94, "sample_size": 30}
  ],
  "dataset_version": "demo-ai-assistant-v1",
  "rubric_version": "arena-v1"
}
```

`DR-001`:

1. If C failure `> 0.05` and B completion `>= 0.80`, verdict `SHIP`, `selected_variant=B`, and `variant_dispositions.C=KILL`.
2. Else if C failure `<= 0.05`, C completion is greater than B, and C cost `<= 0.20`, verdict `SHIP`, `selected_variant=C`.
3. Else if C failure `<= 0.05`, C completion is greater than B, and C cost `> 0.20`, verdict `ITERATE`, `selected_variant=C`, rollout 5%, human approval, fallback B.
4. Else if B completion `>= 0.80`, verdict `SHIP`, `selected_variant=B`; C is explicitly disqualified because it did not improve completion.
5. Else verdict `KILL`, `selected_variant=A`, with all three candidate dispositions `KILL` (A identifies the least risky rejected baseline, not a rollout).

All comparisons use unrounded decimal values. Equality at failure 0.05 is allowed; equality at cost 0.20 ships. The golden path’s A 0.76 to C 0.92 gain is `+16 percentage points`, not 16 percent.

The decision response includes `variant_dispositions`, for example `{"A":"KILL","B":"SHIP","C":"KILL"}` when unsafe C falls back to viable B. The overall verdict describes the product action for `selected_variant`; per-variant dispositions preserve disqualification history. Overall `KILL` is reserved for no viable candidate.

## 7. HTTP API endpoint contracts

| Method/path | Role | Request -> response | Codes |
|---|---|---|---|
| `GET /health/live` | public | none -> process status | 200 |
| `GET /health/ready` | public | none -> DB/ledger/provider readiness | 200, 503 |
| `POST /api/v1/signals` | analyst | canonical signal -> signal | 201 new, 200 duplicate, 409 conflict, 422 |
| `POST /api/v1/signals/batch` | analyst | 1..100 signals -> per-item result | 207, 413, 422 |
| `GET /api/v1/signals` | viewer | filters + cursor -> page | 200, 400 |
| `POST /api/v1/investigations` | analyst | cohort/window -> job | 202, 409, 422 |
| `GET /api/v1/jobs/{job_id}` | viewer | none -> state/result link | 200, 404 |
| `GET /api/v1/jobs/{job_id}/events` | viewer | `Last-Event-ID` -> SSE | 200, 404, 410 |
| `GET /api/v1/evidence/graph` | viewer | root/depth<=3/limit<=500 -> graph | 200, 400 |
| `POST /api/v1/hypotheses` | analyst | evidence IDs/target -> hypothesis job | 202, 422 |
| `POST /api/v1/arenas` | analyst | hypothesis ID -> arena job | 202, 409, 422 |
| `POST /api/v1/arenas/{id}/evaluations` | analyst | dataset/rubric -> evaluation job | 202, 409, 422 |
| `POST /api/v1/decisions` | operator | evaluation ID -> decision | 201, 409, 422, 503 |
| `GET /api/v1/decisions` | viewer | cursor/verdict/variant -> page | 200 |
| `GET /api/v1/decisions/{decision_id}` | viewer | none -> record + chain status | 200, 404 |
| `POST /api/v1/decisions/{id}/packages` | operator | artifact options -> package job | 202, 409, 422 |
| `POST /api/v1/approvals` | operator | action digest/expiry -> approval | 201, 409, 422 |

List pagination defaults to 50, maximum 200, ordered by `(created_at DESC, id DESC)`. Cursor is opaque and tenant-bound. Mutation requests accept `Idempotency-Key` (8..128 printable characters) retained 24 hours; reuse with a different body returns `409`.

Example problem:

```json
{
  "type": "https://founderloop.local/problems/ledger-integrity",
  "title": "Decision ledger integrity check failed",
  "status": 503,
  "detail": "Decision writes are disabled until the projection is repaired.",
  "instance": "/api/v1/decisions",
  "code": "LEDGER_INTEGRITY_FAILURE",
  "request_id": "uuid",
  "errors": []
}
```

SSE messages contain `id: <sequence>`, `event: job.progress`, and JSON `data` with job ID, status, stage, progress `[0,1]`, safe message, and timestamp. Heartbeats are comments every 15 seconds. Replay retains the current local run; an unavailable sequence returns 410 and the UI polls job state.

## 8. Application services

- `IngestSignal`: validate -> redact -> canonicalize -> idempotent insert -> flight event.
- `RunInvestigation`: snapshot eligible signals -> project NetworkX -> detect anomalies -> persist snapshot.
- `GenerateHypothesis`: build evidence-only request -> provider -> validate citations -> persist.
- `CreateArena`: provider/fixture -> enforce A/B/C policy -> persist.
- `EvaluateArena`: execute deterministic dataset -> compute raw metrics -> optional judge -> persist.
- `RecordDecision`: load immutable evaluation -> apply `DR-001` -> hash append/project atomically.
- `BuildExecutionPackage`: validate decision -> render safe filenames/content -> store local manifest.

Each service is idempotent by resource or idempotency key. Failures use stable codes and do not expose provider responses, stack traces, paths, or secrets.

## 9. Security and observability design

Local demo mode uses a configured development principal and binds the API to loopback.
Non-loopback mode is not implemented. A future release must add and verify OIDC JWT
validation for issuer/audience/expiry/org/role before any external binding. Repository
calls always include `org_id`; direct identifiers from requests never remove that
predicate. The local roles are viewer, analyst, operator, and admin.

Variant C tools use explicit allowlists, validated arguments, no shell interpolation, workspace-confined paths, approval digests, and time/step/cost limits. Free text is redacted before logs or provider calls. CSV exports prefix formula-leading cells. Upload size and batch limits are enforced before parsing.

Structured logs and OpenTelemetry spans carry request/correlation/job IDs, safe org hash, module, stage, duration, outcome, provider/model/template version, token counts, and cost. Content and authorization headers are excluded. Metrics include request latency/error, queue/job duration, event-loop lag, provider retries, ledger failures, token/cost totals, and decision verdict counts.

## 10. Compatibility and evolution

OpenAPI is snapshot-tested and generated TypeScript types are checked for drift. SQLite migrations are numbered, forward-only during development, backed up before release, and tested from the previous version. Schema fields are additive in v1; removals or semantic changes require `/api/v2`. Future persistence/queue/graph adapters must pass the same port contract tests before replacing the local baseline.
