# FounderLoop Datasource Plan

## 1. Data principles

FounderLoop stores normalized product evidence, not unrestricted source dumps. Collection is purpose-limited, tenant-scoped, reproducible, and traceable from decision back to source. Raw text and trace content may contain personal or secret data, so ingestion redacts before persistence and embeddings.

## 2. Source inventory and ownership

| Source | Input | Cadence | Natural key | Validation | Retention |
|---|---|---|---|---|---|
| Product telemetry | JSON/NDJSON | streaming/batch | `source_event_id` | event type, session, numeric bounds | raw 90d; aggregate 25mo |
| User feedback | JSON/CSV | hourly/daily | `feedback_id` | rating 1..5, text length, locale | 13mo |
| Interview transcript | JSON | on demand | `interview_id` | consent, speaker turns, timestamps | 13mo or consent withdrawal |
| AI/agent traces | OTLP/JSON | streaming | `trace_id + span_id` | span times, status, token/cost nonnegative | 30d raw; aggregate 13mo |
| Evaluation results | JSON | per run | `eval_run_id + case_id` | rubric version, score range | 25mo |
| FinOps billing | JSON/CSV | daily | provider record ID | currency USD, nonnegative units/cost | 25mo |

Source connectors use a least-privilege read credential held by the secret manager. The data owner documents consent/legal basis before enabling a production connector.

## 3. Canonical envelope

```json
{
  "schema_version": "1.0",
  "signal_id": "018f7d1e-9b9d-7f31-a438-3f5b87c3ea43",
  "org_id": "3f654879-23a8-49f1-889f-f198438e393a",
  "source_type": "telemetry",
  "source_event_id": "posthog:evt-10042",
  "occurred_at": "2026-07-20T10:15:30Z",
  "ingested_at": "2026-07-20T10:15:32Z",
  "session_id": "ses_demo_0042",
  "user_ref": "usr_hmac_84d2",
  "cohort_refs": ["enterprise_trial"],
  "payload": {"event_name": "task_completed", "metric_name": "task_completion", "metric_value": 1},
  "provenance": {"connector": "demo_loader", "source_uri": "dataset://telemetry_events.json", "checksum_sha256": "<64-hex>"}
}
```

Required fields are `schema_version`, `signal_id`, `org_id`, `source_type`, `source_event_id`, `occurred_at`, `ingested_at`, `session_id`, `payload`, and `provenance.checksum_sha256`. Allowed `source_type` values are `telemetry`, `user_feedback`, `interview_transcript`, `ai_trace`, `eval_result`, `finops_cost`. Unknown top-level fields are rejected. Payloads are discriminated by source type.

### Payload contracts

| Type | Required | Optional/rules |
|---|---|---|
| telemetry | `event_name` | metric name/value; duration >=0; task outcome enum |
| user_feedback | `feedback_id`, `rating`, `qualitative_text` | rating integer 1..5; text 1..10,000 chars |
| interview_transcript | `interview_id`, `consent=true`, `turns[]` | turns need speaker, start/end, text; end >= start |
| ai_trace | `trace_id`, `span_id`, `operation`, `status` | tokens/cost/latency >=0; prompts redacted by default |
| eval_result | `eval_run_id`, `case_id`, `rubric_version`, `scores` | each score 0..1; deterministic flag |
| finops_cost | `billing_id`, `provider`, `cost_usd` | cost >=0; usage and model identifiers |

`user_ref` is expected to arrive as an upstream tenant-keyed HMAC pseudonym; the demo
fixtures already satisfy that contract. If a supported direct-identifier pattern reaches
an identity field, the local boundary replaces it with a deterministic redaction digest
before storage. That digest is a safety fallback, not a production identity service.
Free text passes bearer-token, API-key, email, and phone redaction before storage.

## 4. Authoritative SQLite and graph projection schema

| Table | Key | Important columns/constraints |
|---|---|---|
| `signals` | `(org_id, signal_id)` | unique `(org_id, source_type, source_event_id)`; canonical JSONB; event/ingest time |
| `signal_text` | `(org_id, signal_id)` | redacted text, redaction version, language |
| `embeddings` | `(org_id, entity_type, entity_id, model_version)` | local vector blob/JSON, fixed dimension, content checksum; optional for deterministic links |
| `graph_nodes` | `(org_id, node_id)` | type, properties JSONB, source evidence IDs |
| `graph_edges` | `(org_id, edge_id)` | from/to, relation enum, score 0..1, provenance |
| `hypotheses` | `(org_id, hypothesis_id)` | display ID, status, evidence IDs, target metric |
| `arenas` / `variants` | tenant IDs | exactly one A, B, C per arena; typed controls |
| `evaluation_runs` / `metric_results` | tenant IDs | dataset/rubric/code version, raw numerator/denominator |
| `decisions` | `decision_id` | globally ordered SHA-256 hash chain; org scope, verdict, selected variant, dispositions, supersedes optional; update/delete denied |
| `execution_packages` | tenant IDs | decision FK, artifact manifest, approval state |
| `job_events` | `(org_id, job_id, sequence)` | monotonic sequence for SSE replay |

SQLite runs with WAL, foreign keys, a 5-second busy timeout, and one process writer. Application repository methods require explicit `org_id` and test every read/write for tenant scope. A database trigger makes decision rows update/delete resistant; a process lock serializes all writes. PostgreSQL/pgvector is a deferred adapter and is not required by the v1 schema.

## 5. Evidence graph model

Node types: `Signal`, `Metric`, `Anomaly`, `Cohort`, `Insight`, `Hypothesis`, `Variant`, `Evaluation`, `Decision`. Edge types: `OBSERVED_IN`, `MEASURES`, `CORRELATES_WITH`, `MANIFESTS_IN`, `CAUSED_BY_CANDIDATE`, `SUPPORTS`, `CONTRADICTS`, `EVALUATES`, `RESULTED_IN`.

`CAUSED_BY_CANDIDATE` never asserts causal proof. Semantic links require cosine similarity `> 0.82`, the embedding model version, and source evidence; deterministic shared-session links do not require embeddings.

## 6. Synthetic golden-path dataset

`datasets/demo_ai_assistant/manifest.json` records schema version, seed `20260722`, generator commit, record counts, checksums, and the label `synthetic_demo_only`.

| File | Count | Required scenario signal |
|---|---:|---|
| `feedback_comments.json` | 50 | 21 negative; 13/21 (61.9%, displayed 62%) cite context switching |
| `interview_transcripts.json` | 10 | consented, fictional, at least 2 corroborating workflows |
| `telemetry_events.json` | 500 | activation +31%, WAU +18%, W4 retention -12%, satisfaction -8%; manifest declares relative/point change method |
| `agent_traces.json` | 120 | retries, approvals, failures, latency, tokens; no actual secrets |
| `finops_billing.json` | 120 | total cost supports +37% relative change and joins to traces |
| `eval_results.json` | 90 | 30 tasks x A/B/C with deterministic outcomes and rubric scores |

The arena fixture yields A/B/C completion rates 76%/84%/92%, Variant C failure 4%, and costs $0.08/$0.14/$0.39. The expected decision is `ITERATE` Variant C with a 5% low-risk rollout and approval fallback to B. These are controlled demo assertions, not production findings.

## 7. Pipeline and failure handling

```mermaid
flowchart LR
    S[Source connector] --> Q[Quarantine]
    Q --> V[Schema + policy validation]
    V -->|valid| R[Redact + normalize]
    V -->|invalid| D[Dead-letter record]
    R --> P[(SQLite/WAL canonical store)]
    P --> E[Optional local embedding step]
    P --> G[NetworkX graph projector]
    E --> G
    G --> H[Hypothesis pipeline]
    P --> M[Metric aggregates]
    H --> A[Arena/Eval/Decision]
    M --> A
```

- At-least-once delivery is safe through the unique natural key; identical replays return the existing ID, conflicting replays return `409`.
- Each batch returns accepted, duplicate, rejected counts and per-record error codes. One invalid record does not discard valid records.
- Event-time windows include late data for 24 hours. Later events trigger an aggregate correction event, not silent mutation of a published decision.
- Optional embedding failures remain retryable; deterministic shared-key links still project and the graph reports `degraded` for semantic links.
- Schema evolution is additive within `1.x`; incompatible changes require `2.0`, dual readers, backfill, and contract tests.

## 8. Data quality SLOs and checks

| Check | Target | Test/alert |
|---|---:|---|
| Required-field validity | >= 99.5% production; 100% fixture | `UT-SIG-001`, source-quality alert |
| Duplicate canonical rows | 0 | `UT-SIG-003` |
| Cross-file referential integrity | 100% | `IT-DAT-001` |
| Event timestamp parseability | 100% fixture | `UT-SIG-002` |
| Redaction recall on seeded sensitive patterns | 100% | `SEC-DAT-002` |
| Metric recomputation matches manifest | exact within 1e-9 | `IT-DAT-002` |
| Trace-to-billing join | >= 99% fixture | `IT-DAT-003` |

## 9. Privacy, governance, deletion, and recovery

Access is RBAC-audited. Encryption is TLS in transit and provider-managed encryption at rest. Logs exclude content, tokens, credentials, and raw prompts. A deletion request tombstones the pseudonym, deletes eligible text/embeddings, rebuilds derived graph material, and records an audit event within 30 days. Decisions retain non-personal aggregate evidence; if provenance is removed, the record shows `evidence_withdrawn`.

Daily backups use the SQLite online backup API so WAL state is consistent. Quarterly restore tests verify checksums, `PRAGMA integrity_check`, tenant-scoped repositories, decision hash chain, atomic projection, and migrations. Dataset manifests and generator seeds make demo data reproducible. PostgreSQL/pgvector and Neo4j remain future adapters behind the same contracts.
