# FounderLoop Deployment Plan

## 1. Deployment contract and scope

FounderLoop v1 is a local-first modular monolith with two deployable processes:

- `founderloop-api`: one Python 3.11+ FastAPI process containing the application services and all domain modules. It is the sole SQLite writer.
- `founderloop-web`: one Next.js `14.2.35` App Router process serving the browser UI and calling the API over an internal network.

SQLite in WAL mode is the authoritative store. NetworkX is an in-process, reproducible projection rebuilt from persisted evidence. `DECISIONS.md` is an atomic Markdown projection of immutable, hash-chained database records; it is not a second source of truth. The deterministic provider is the default and requires no network. Anthropic is an optional adapter enabled only by explicit configuration.

The supported v1 deployment is a single host with a durable local volume and exactly one API replica. Horizontal API scaling, shared network filesystems, multiple writers, Kubernetes, PostgreSQL, Redis/Celery, Neo4j, and zero-downtime multi-node failover are outside this release. A future persistence adapter must pass the port contract and migration tests before that constraint changes.

## 2. Release artifacts

Every release produces immutable, version-labelled artifacts:

| Artifact | Required contents | Release evidence |
|---|---|---|
| API image | Python application, numbered SQLite migrations, non-root runtime, health check | image digest and SBOM |
| Web image | Next.js `14.2.35` production build, generated API types, non-root runtime | image digest and SBOM |
| Source archive | documentation, lockfiles, migration and operations scripts | Git commit and checksum |
| Dataset bundle | `demo-ai-assistant-v1` fixtures and manifest only | file counts and SHA-256 manifest |
| Evidence bundle | JUnit, coverage, OpenAPI diff, UI tests, security scans, operations drill | CI run ID and retention link |

Images are pinned by digest in release manifests. Runtime base images and direct dependencies are locked and scanned. A release never bakes `.env`, API keys, database files, ledger files, uploads, test reports, or source feedback into an image.

## 3. Environment topology

| Environment | Provider | Persistence | Exposure | Purpose |
|---|---|---|---|---|
| developer | deterministic | disposable or developer-local volume | loopback | implementation and manual testing |
| CI | deterministic; network denied | temporary directory per job | job-local | repeatable gates |
| local demo | deterministic | dedicated local volume | loopback only | golden-path review and release candidate |
| staging/production | unsupported in this release | not applicable | OIDC/TLS perimeter not implemented | future qualification only |

Demo data is visibly labelled. There is no staging or production promotion path in this
release; those environments require implemented OIDC, distinct credentials/audiences,
separate volumes, backup/restore evidence, and requalification before use.

## 4. Runtime configuration

Configuration is loaded from environment variables and validated at startup. Secrets are injected by the deployment platform; they are never committed or logged.

| Variable | Required/default | Constraint |
|---|---|---|
| `FOUNDERLOOP_ENV` | required | `development | ci | staging | production` |
| `FOUNDERLOOP_BIND_HOST` | `127.0.0.1` | non-loopback unsupported in this release |
| `FOUNDERLOOP_PORT` | `8000` | API listen port |
| `FOUNDERLOOP_DATA_DIR` | required outside CI | absolute directory on one durable local filesystem |
| `FOUNDERLOOP_DB_PATH` | `${FOUNDERLOOP_DATA_DIR}/founderloop.sqlite3` | must remain on the same host as the API writer |
| `FOUNDERLOOP_LEDGER_PATH` | `${FOUNDERLOOP_DATA_DIR}/DECISIONS.md` | temporary projection file must be on the same filesystem for atomic replace |
| `FOUNDERLOOP_PROVIDER` | `deterministic` | `deterministic | anthropic` |
| `FOUNDERLOOP_ANTHROPIC_MODEL` | required for Anthropic | allowlisted, explicitly pinned model ID |
| `ANTHROPIC_API_KEY` | required for Anthropic | secret injection only |
| `FOUNDERLOOP_PROVIDER_TIMEOUT_SECONDS` | `30` | positive and bounded |
| `FOUNDERLOOP_PROVIDER_MAX_RETRIES` | `2` | `0..3`; exponential backoff with jitter |
| `FOUNDERLOOP_PROVIDER_MAX_TOKENS` | required for Anthropic | positive, bounded per request |
| `FOUNDERLOOP_PROVIDER_BUDGET_USD` | required for Anthropic | hard run/request budget; does not alter the decision ceiling |
| `FOUNDERLOOP_OIDC_ISSUER` / `AUDIENCE` | not consumed | reserved for a future authenticated release |
| `NEXT_PUBLIC_FOUNDERLOOP_API_BASE_URL` | required by web build | public HTTPS API base, no secret |

The business rule is fixed independently of provider spend controls: cost per completed task `<= $0.20` is eligible to `SHIP`; a value above `$0.20` follows `DR-001`. Verdict is exactly `SHIP | ITERATE | KILL`; the chosen `A | B | C` value is stored separately as `selected_variant`.

## 5. Container and process design

Docker with Docker Compose v2 is the reference packaging/runtime path. The reference
`compose.yaml` defines `api` and `web` services on a private network, a named data volume
mounted only by the API, non-root users, health checks, and graceful stop behavior. The
web container does not mount the database or ledger. Compose publishes loopback only;
external reverse-proxy deployment is unsupported until authentication is implemented.

The implementation must support this deployment smoke sequence:

```powershell
docker compose build --pull
docker compose up -d
Invoke-RestMethod http://127.0.0.1:8000/health/live
Invoke-RestMethod http://127.0.0.1:8000/health/ready
Invoke-WebRequest http://127.0.0.1:3000/dashboard -UseBasicParsing
docker compose down
```

Compose health dependencies must not start readiness-dependent smoke work until the API is ready. `docker compose down` preserves the named data volume; volume deletion is never part of an ordinary stop or rollback.

The API starts with one process and one worker. Startup must:

1. validate configuration and filesystem ownership;
2. acquire the single-writer lock or exit non-zero;
3. open SQLite with `journal_mode=WAL`, `foreign_keys=ON`, and `busy_timeout=5000`;
4. apply approved forward migrations inside a backup-protected operation;
5. verify every decision hash chain and compare the Markdown projection;
6. expose readiness only after all required checks pass.

`GET /health/live` proves the process loop is alive. `GET /health/ready` proves database access, writer ownership, ledger integrity, and required provider configuration. Anthropic reachability is reported as degraded/retryable unless the current operation requires it; deterministic browsing and evaluation remain available.

## 6. CI/CD pipeline

Pull requests run, in order:

1. **Static:** formatting, lint, Python typing, TypeScript checking, lockfile validation, secret scan, SAST, dependency and license scans.
2. **Contract/unit:** OpenAPI snapshot, generated TypeScript client drift, Python unit/property tests, UI component/accessibility tests.
3. **Integration/evaluation/security:** FastAPI + temporary SQLite/WAL + NetworkX + temporary ledger tests, deterministic provider evals with network denied, and authorization/tenant/approval tests.
4. **Build:** reproducible API and Next.js `14.2.35` builds, non-root container smoke, image scan, SBOM and signed provenance.
5. **End-to-end:** disposable seeded stack, health/readiness checks, Playwright golden and degraded paths.

Main additionally runs the fixed-profile performance suite. A version tag creates a release candidate and runs migration, backup/restore, hash-chain verification, atomic projection, and prior-image rollback drills. Production promotion is a manual, auditable approval that references the exact image digests and evidence bundle. CI must never make live Anthropic calls; optional adapter smoke is a protected scheduled job with an explicit small budget.

## 7. Deployment runbook

### Pre-deploy

1. Confirm all release gates in `TEST_STRATEGY_AND_PLAN.md` and mapped cases in `SYSTEM_TEST_CASES.md` passed for the candidate commit.
2. Verify image signatures/digests, SBOMs, vulnerability policy, configuration schema, disk capacity, and backup destination.
3. Quiesce decision writes. Snapshot the database using SQLite's online backup API; copy the ledger projection and write a SHA-256 manifest.
4. Restore the backup into a disposable directory, run migrations and ledger verification there, and retain the result.

### Deploy

1. Pull images by digest and place the validated environment file/secret references.
2. Stop the old API gracefully; wait for active jobs to reach a terminal/retryable state.
3. Start the new API as the only writer. Require `GET /health/live` and `GET /health/ready` to return 200.
4. Start the web process and verify its server-side API route plus browser smoke.
5. Run a read-only ledger verification and one idempotent synthetic signal ingestion in the designated smoke tenant.
6. Record commit, digests, migration version, backup manifest, smoke results, operator, and UTC timestamps.

### Post-deploy

Observe readiness, HTTP error rate, event-loop lag, provider retries/cost, SQLite busy/transaction duration, disk usage, job failures, and ledger integrity errors. Any `LEDGER_INTEGRITY_FAILURE` disables decision writes and triggers the recovery runbook; it must never be bypassed to obtain a green check.

## 8. Persistence, backup, and recovery

The database, `-wal`, and `-shm` files are a live set and must not be copied independently while writes continue. Backups use SQLite's online backup API from the writer process or a documented quiesced checkpoint. A successful backup includes database integrity output, schema version, ledger projection, last decision ID/hash per organization, SHA-256 manifest, application version, and UTC time.

Retention for the reference deployment is 7 daily, 4 weekly, and 3 monthly encrypted backups. Restore drills run for every release and at least monthly thereafter. The target is RPO <= 24 hours and RTO <= 4 hours for the single-node reference deployment; environments needing tighter objectives require a different authoritative persistence adapter.

Recovery order is: stop the writer, preserve the suspect directory read-only, restore database and projection together into a new verified directory, run `PRAGMA integrity_check`, apply supported migrations, verify every hash chain and re-render/compare `DECISIONS.md`, then atomically switch the configured data directory. Never edit a decision row or ledger projection to repair history.

## 9. Rollback

Application rollback uses the prior image digests. If no migration ran, stop the candidate, start the prior API as the only writer, and run readiness plus ledger verification. If a forward-only migration ran, restore the pre-deploy backup to a new directory and run the prior image's restore compatibility check before switching. Data created under the candidate is retained as a quarantined evidence set; operators do not silently merge or discard it.

Rollback triggers include failed readiness after the deployment window, ledger mismatch, migration/integrity failure, cross-tenant exposure, severity-1/2 security defect, or sustained error/latency breach. Provider degradation alone switches to the deterministic adapter when policy permits; it does not justify corrupting or bypassing stored state.

## 10. Security and operational controls

- Bind to loopback. Non-loopback is unsupported until TLS plus verified OIDC issuer/audience/expiry/org/role validation is implemented.
- Keep the API data volume private; the browser and web process never receive paths, provider secrets, raw database access, or authorization headers in logs.
- Redact free text before logs/provider calls; log safe organization hashes and correlation IDs. Scan generated packages for path traversal, secrets, and unsafe filenames.
- Variant C uses an explicit tool allowlist, validated arguments, workspace confinement, maximum steps/time/cost, approval digest and expiry, and fallback to B. Production mutation is never autonomous.
- Rotate credentials through the secret manager and restart only the affected process. Do not place secrets in command history or support bundles.

## 11. Release acceptance and ownership

Engineering owns build integrity and migrations; Security owns scan exceptions and OIDC policy; Operations owns backups, restore/rollback drills, monitoring, and production promotion; Product owns decision-rule changes and dataset/rubric versions. A release is deployable only when the CI evidence, operations drills, and manual approval are attached to one immutable candidate. Exact, auditable release criteria are defined in `SMART_EVALUATION_CRITERIA.md`.
