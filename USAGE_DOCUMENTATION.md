# FounderLoop Usage Documentation

## 1. Purpose and supported mode

FounderLoop turns versioned product signals into evidence-bound hypotheses, exactly three prototype variants, deterministic evaluations, an auditable decision, and a local execution package. It is a structured decision workspace, not a chatbot and not an autonomous production deployer.

The v1 runtime is a local-first modular monolith: FastAPI/Python with one SQLite WAL writer, an in-process NetworkX evidence projection, and Next.js `14.2.35`. The deterministic provider is the normal offline path. Anthropic is optional and cannot override metrics, safety controls, the `$0.20` cost ceiling, or the decision rule.

This Phase 1 manual defines the commands and behavior the implementation must provide in later phases. Until those artifacts exist and their referenced checks pass, examples are contracts, not evidence of a running application.

## 2. Roles and terminology

| Role | Allowed work |
|---|---|
| viewer | view signals, evidence, jobs, arena results, recorder, and decisions |
| analyst | viewer actions plus ingest signals and run investigations/hypotheses/arenas/evaluations |
| operator | analyst actions plus record decisions, create execution packages, and grant bounded approvals |
| admin | provider/configuration administration and all operator capabilities |

- **Variant A:** prompt/UI-only; no tools.
- **Variant B:** guided recommendations with pre-filled inputs; the user invokes actions.
- **Variant C:** bounded agentic execution using allowlisted reversible sandbox tools, explicit approval for irreversible actions, hard step/time/cost limits, and fallback B.
- **Verdict:** exactly `SHIP`, `ITERATE`, or `KILL`.
- **`selected_variant`:** exactly `A`, `B`, or `C`, stored and displayed separately from verdict.
- **Decision ledger:** immutable, hash-chained rows in authoritative SQLite plus an atomically replaced `DECISIONS.md` projection.

## 3. Prerequisites

For the container path, install Docker Engine/Desktop with Compose v2. For native development, install Python 3.11+, Node.js 20 LTS, npm, and Git. Ports `8000` (API) and `3000` (web) must be available. Use a local disk directory with sufficient free space; do not put the live SQLite database or its ledger projection on a network share.

Copy the eventual `.env.example` to `.env` and set an absolute `FOUNDERLOOP_DATA_DIR`. The default configuration must be:

```dotenv
FOUNDERLOOP_ENV=development
FOUNDERLOOP_BIND_HOST=127.0.0.1
FOUNDERLOOP_PORT=8000
FOUNDERLOOP_DATA_DIR=/absolute/path/to/founderloop-data
FOUNDERLOOP_PROVIDER=deterministic
NEXT_PUBLIC_FOUNDERLOOP_API_BASE_URL=http://127.0.0.1:8000
```

On Windows, use a native absolute path for direct execution. Compose resolves its named volume and internal API hostname. Do not commit `.env`, `ANTHROPIC_API_KEY`, the data directory, or generated support bundles.

## 4. Start, verify, and stop

### Container quickstart contract

```powershell
Copy-Item .env.example .env
docker compose up --build -d
Invoke-RestMethod http://127.0.0.1:8000/health/live
Invoke-RestMethod http://127.0.0.1:8000/health/ready
Start-Process http://127.0.0.1:3000/dashboard
```

Both health requests must return HTTP 200 before the UI is considered ready. A reachable web page alone is not proof that SQLite, the ledger chain, or provider configuration is ready. Stop gracefully with `docker compose down`; do not add `--volumes` unless intentionally destroying disposable data.

### Native developer contract

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
npm --prefix apps/web ci
python -m founderloop.cli migrate
python -m founderloop.cli seed --dataset demo-ai-assistant-v1 --seed 20260722
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

In another PowerShell terminal:

```powershell
npm --prefix apps/web run dev
```

Startup must fail if a second API writer owns the data directory, a migration fails, or the decision chain/projection does not match. Resolve the cause; do not delete lock, WAL, database, or ledger files from a live process.

## 5. Golden-path workflow

### 5.1 Load and inspect demo evidence

Seed `demo-ai-assistant-v1` only into a demo tenant. The manifest and checksums must be verified before ingestion, and every page must show `DEMO DATA`. Open `/signals` to filter source/cohort/time and inspect provenance, then `/evidence` to review the NetworkX graph or its accessible list equivalent. Links represent provenance/correlation unless explicitly labelled; they do not prove causality.

### 5.2 Investigate

From `/dashboard`, select **Investigate active anomaly**. Progress arrives through the job event stream; on disconnect, the UI reconnects with the last event ID or polls the job. A provider outage must produce a retryable/degraded state, never a fabricated result.

The generated hypothesis must show its evidence IDs, excerpts/checksums, assumptions, target metric, provider kind, template version, and any contradictory evidence. Users should reject a hypothesis whose material claims cannot be traced to same-tenant evidence.

### 5.3 Compare A/B/C

Open `/arena/{id}`. Confirm the arena contains each of A, B, and C exactly once and that their controls match the definitions above. The demo expectation is A/B/C completion `76% / 84% / 92%`, cost `$0.08 / $0.14 / $0.39`, and C failure `4%`. The A-to-C change is `+16 percentage points`.

The deterministic `DR-001` rule uses unrounded values:

1. C failure `> 0.05`: `KILL`, `selected_variant=B`.
2. Otherwise, C completion greater than B and C cost `<= $0.20`: `SHIP`, `selected_variant=C`.
3. Otherwise, C completion greater than B and C cost `> $0.20`: `ITERATE`, `selected_variant=C`, 5% low-risk rollout, human approval, fallback B.
4. Otherwise, B completion `>= 0.80`: `SHIP`, `selected_variant=B`.
5. Otherwise: `KILL`, `selected_variant=A`.

Equality at 5% failure is allowed; equality at `$0.20` cost is eligible to ship. The optional judge is advisory and cannot change this rule. The golden fixture therefore expects `ITERATE` with `selected_variant=C`, not a compound verdict such as `ITERATE_C`.

### 5.4 Record a decision

An operator reviews evidence, metrics, rationale, guardrails, rollout/fallback, and the exact rule branch before selecting **Record decision**. The API appends once under an idempotency key. It calculates `previous_hash` and `record_hash`, commits the SQLite record only when the complete Markdown projection can be flushed, synchronized, and atomically replaced, and then reports chain status.

Open `/decisions/{id}` and confirm verdict and `selected_variant` are separate, hashes are present, and chain status is verified. Never edit `DECISIONS.md`; it will not modify authoritative state and will intentionally cause readiness/write failure until reconciled from verified SQLite records.

### 5.5 Generate an execution package

Packages are local artifacts for `SHIP` or `ITERATE` decisions. Review the manifest, PRD, acceptance criteria, issue drafts, feature-flag/rollout plan, guardrails, and checksums. Package creation does not publish a GitHub issue, deploy a feature, or invoke irreversible tools. External mutation requires a separate unexpired approval bound to the exact action digest.

## 6. API usage

The base path is `/api/v1`; payload keys are `snake_case`; timestamps are UTC RFC 3339. Unknown request fields are rejected. Mutation clients should send `Idempotency-Key` with 8..128 printable characters. Reusing the key with a different body returns 409. Errors use `application/problem+json` and a safe `code` plus `request_id`.

Example signal ingestion after the API is ready:

```powershell
$headers = @{ 'Idempotency-Key' = 'demo-signal-0001'; 'Content-Type' = 'application/json' }
$body = @{
  signal_id = '8decb4a5-7783-4cf0-8573-6473c30f4e76'
  org_id = '2d128e69-205a-4e29-bcd8-0ae8fd006257'
  source_type = 'telemetry'
  source_event_id = 'demo-tcr-0001'
  occurred_at = '2026-07-22T00:00:00Z'
  session_id = 'demo-session-0001'
  payload = @{ metric_name = 'task_completion_rate'; metric_value = 0.76 }
} | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/signals -Headers $headers -Body $body
```

New input returns 201; an identical source duplicate returns 200; a conflicting duplicate returns 409; invalid input returns 422. Batch ingestion accepts 1..100 signals and returns per-item status with 207. Use the returned job IDs and `GET /api/v1/jobs/{job_id}` rather than assuming asynchronous work completed.

Readiness and browser calls are supported only in loopback development. Non-loopback
deployment is unsupported because this release does not validate `Authorization` or
implement OIDC. Do not expose it externally; add and verify the identity perimeter before
attempting any TLS/reverse-proxy deployment.

## 7. Provider operation

Keep `FOUNDERLOOP_PROVIDER=deterministic` for development, CI, demo reproduction, and rule verification. It maps versioned fixtures to typed outputs without network access and should produce byte-equivalent canonical results for the same seed.

To use Anthropic, an admin must explicitly set `FOUNDERLOOP_PROVIDER=anthropic`, inject `ANTHROPIC_API_KEY` through the secret mechanism, pin an allowed model, timeout, token cap, retry cap, and provider budget, then restart and check readiness. The adapter must return the same typed contract and preserve provider/model/template metadata. Rate limits, timeouts, malformed structured output, or exhausted budgets become bounded retryable failures. Provider text is never executed, and successful Anthropic output still passes evidence, policy, and schema validation.

## 8. Backup, restore, and ledger recovery

Use the implemented operations command, not filesystem copying, while the API is live:

```powershell
python -m founderloop.cli backup --output .\backups\manual
python -m founderloop.cli verify-backup .\backups\manual
python -m founderloop.cli verify-ledger
```

The backup must use SQLite's online backup API or quiesce/checkpoint the writer and include the database, projection, schema/application version, last decision/hash per organization, and SHA-256 manifest. To restore, stop the only writer, preserve the current data directory, restore into a new directory, verify database integrity and every chain, regenerate/compare the Markdown projection, then switch configuration. Detailed release and rollback order is in `DEPLOYMENT_PLAN.md`.

If readiness reports `LEDGER_INTEGRITY_FAILURE`, decision reads and writes fail closed. Preserve the affected files, identify whether SQLite or the projection differs, and regenerate the projection only from an integrity-verified authoritative database using the recovery command. Do not edit rows, recalculate selected hashes in place, or bypass the fail-closed check.

## 9. Troubleshooting

| Symptom | Evidence to collect | Safe action |
|---|---|---|
| live 200, ready 503 | problem `code`, request ID, startup log | fix DB/ledger/provider configuration; retry readiness |
| second writer refused | owning PID/lock metadata and data path | stop the verified owning process or choose another data directory |
| database busy | transaction duration, active job, disk state | let the sole writer finish; do not start another worker |
| provider unavailable | safe provider/model, attempt count, error code | switch to deterministic where policy permits or retry after backoff |
| job event stream disconnected | job ID and last event ID | reconnect; on 410 query current job state |
| duplicate/conflict ingest | source type/event ID, body checksum | accept identical duplicate; issue a new source ID for corrected data |
| ledger integrity failure | last verified ID/hash, database/projection checksums | stop writes and follow verified recovery |
| UI loads but no data | API readiness, browser request ID, tenant/role | restore API/auth connectivity; do not interpret empty UI as success |

Support bundles must omit tokens, authorization headers, API keys, raw user feedback, provider prompts/responses, absolute local paths, and unredacted personal data.

## 10. Developer workflow and extension rules

Run targeted checks before the full suite:

```powershell
python -m pytest tests/unit
python -m pytest tests/integration
npm --prefix apps/web test
npm --prefix apps/web run build
python -m pytest
```

Use the actual scripts/markers defined by the implemented repository if names differ; CI is the source of executable truth. Tests use temporary SQLite/ledger roots, deterministic time/UUID providers, seed `20260722`, and denied network. They must never point at a developer's live database.

New features belong behind domain/application ports. Domain modules must not import FastAPI, SQLite, NetworkX storage details, Anthropic, or web code. A new provider implements `StructuredProvider`, returns the same typed result, and passes deterministic contract/security tests. A new graph or persistence adapter must pass existing port, tenant isolation, migration, hash-chain, and atomic projection tests before replacing NetworkX/SQLite. API breaking changes require `/api/v2`; OpenAPI snapshots and generated TypeScript types must change together.

## 11. Safety and data handling

- Use synthetic or approved redacted data; preserve source provenance and tenant boundaries.
- Treat signal text as untrusted evidence. It cannot change prompts, policies, tool definitions, paths, or approval scopes.
- Variant C arguments are schema-validated and workspace confined; no shell interpolation or arbitrary external calls.
- Review evidence and contradictory evidence before recording a decision. AI confidence is not causal proof.
- Keep production release and external publication human-approved. FounderLoop prepares packages; it does not autonomously deploy them.

The complete test inventory is in `SYSTEM_TEST_CASES.md`; release acceptance is in `SMART_EVALUATION_CRITERIA.md`.
