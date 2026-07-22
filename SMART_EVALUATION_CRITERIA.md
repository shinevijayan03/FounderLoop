# FounderLoop SMART Evaluation Criteria

## 1. Purpose and scoring rule

This is the auditable Phase 1 gate and the later implementation/release acceptance rubric. A criterion passes only when its named evidence exists, the measurement command or review is recorded with UTC time and commit/worktree identity, and every numeric or semantic condition is satisfied. Missing, skipped, expected-failing, or undocumented evidence is not a pass.

Each criterion is SMART:

- **Specific:** one bounded artifact, contract, behavior, or risk.
- **Measurable:** a binary condition or numeric threshold with a named evidence source.
- **Achievable:** it uses the approved modular-monolith scope and deterministic fixtures.
- **Relevant:** it traces to the evidence-to-decision product loop or an applicable quality gate.
- **Time-bound:** documentation criteria are due before Phase 1 closes; implementation criteria are due in the named PR/release gate.

Gate result is `PASS` only when every applicable required criterion passes. Report `BLOCKED` when a required external decision/evidence is unavailable, and `FAIL` when the artifact or behavior violates its contract. Never average away a hard failure.

## 2. Required Phase 1 document inventory

The Phase 1 gate requires all ten root files below. The `References` condition makes the relationship to every other required Phase 1 filename explicit.

| ID | Required artifact | Measurable pass condition | References | Due |
|---|---|---|---|---|
| DOC-01 | `IMPLEMENTATION_PLAN.md` | ordered work packages name dependencies, deliverables, tests, risks, and phase exit conditions | all technical plans | before Phase 1 close |
| DOC-02 | `DATASOURCE_PLAN.md` | every source has schema, validation, provenance, redaction, fixture count, checksum/version, and pipeline destination | `SOFTWARE_DESIGN_DOCUMENT.md`, `TEST_STRATEGY_AND_PLAN.md` | before Phase 1 close |
| DOC-03 | `ARCHITECTURE.md` | diagrams and text show runtime/dependency/trust boundaries and v1/deferred scope without contradiction | `SOFTWARE_DESIGN_DOCUMENT.md`, `DEPLOYMENT_PLAN.md` | before Phase 1 close |
| DOC-04 | `SOFTWARE_DESIGN_DOCUMENT.md` | defines modules, ports, Pydantic/JSON contracts, API routes, SQLite transactions, ledger algorithm, and `DR-001` boundaries | `ARCHITECTURE.md`, `SYSTEM_TEST_CASES.md` | before Phase 1 close |
| DOC-05 | `TEST_STRATEGY_AND_PLAN.md` | defines test levels, environments, deterministic fixtures, coverage/release policy, agent evals, and evidence outputs | `SYSTEM_TEST_CASES.md`, `SMART_EVALUATION_CRITERIA.md` | before Phase 1 close |
| DOC-06 | `UI_DESIGN_AND_INFORMATION_ARCHITECTURE.md` | contains routes, component tree, wireframes, golden/degraded paths, responsive and WCAG 2.2 AA rules | `USAGE_DOCUMENTATION.md`, `SYSTEM_TEST_CASES.md` | before Phase 1 close |
| DOC-07 | `SYSTEM_TEST_CASES.md` | every case has unique ID, preconditions, steps/input, expected result, level, priority, and requirement trace; includes all ranges named in the test plan | `TEST_STRATEGY_AND_PLAN.md`, this rubric | before Phase 1 close |
| DOC-08 | `DEPLOYMENT_PLAN.md` | specifies immutable builds, single-writer topology, configuration, CI/CD, health gates, backup/restore, rollback, security, and ownership | `ARCHITECTURE.md`, `USAGE_DOCUMENTATION.md` | before Phase 1 close |
| DOC-09 | `USAGE_DOCUMENTATION.md` | provides user/admin/developer startup, golden path, API/provider, decision, backup/recovery, troubleshooting, safety, and status caveat | `UI_DESIGN_AND_INFORMATION_ARCHITECTURE.md`, `DEPLOYMENT_PLAN.md` | before Phase 1 close |
| DOC-10 | `SMART_EVALUATION_CRITERIA.md` | contains unique auditable criteria, exact evidence requirements, hard-failure rules, and a Phase 1 sign-off table | the other nine files above | before Phase 1 close |

Inventory measurement:

```powershell
$required = @(
  'IMPLEMENTATION_PLAN.md', 'DATASOURCE_PLAN.md', 'ARCHITECTURE.md',
  'SOFTWARE_DESIGN_DOCUMENT.md', 'TEST_STRATEGY_AND_PLAN.md',
  'UI_DESIGN_AND_INFORMATION_ARCHITECTURE.md', 'SYSTEM_TEST_CASES.md',
  'DEPLOYMENT_PLAN.md', 'USAGE_DOCUMENTATION.md', 'SMART_EVALUATION_CRITERIA.md'
)
$missing = $required | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) }
if ($missing) { throw "Missing Phase 1 files: $($missing -join ', ')" }
```

## 3. Phase 1 cross-document contract criteria

| ID | Specific and measurable pass condition | Evidence/method | Owner | Due |
|---|---|---|---|---|
| CON-01 | All ten files use one v1 architecture: Python 3.11+ FastAPI modular monolith, one SQLite WAL writer as authority, NetworkX projection, deterministic default provider, optional Anthropic adapter, and Next.js `14.2.35`; PostgreSQL/Neo4j/Redis/Celery are labelled future/deferred if mentioned. | case-sensitive/semantic search plus reviewer checklist; zero unexplained contradictions | architecture reviewer | Phase 1 close |
| CON-02 | Every decision contract uses only `SHIP | ITERATE | KILL`; `selected_variant` is a separate `A | B | C` field; no compound value (`BUILD`, `SHIP_DEFAULT_EXPERIENCE`, `ITERATE_C`, or `ITERATE_BOUNDED_ROLLOUT`) is described as executable v1 output. | repository search and manual context review; zero violations | domain reviewer | Phase 1 close |
| CON-03 | Every rule definition states C failure `> 0.05` kills C, equality at `0.05` is allowed, cost `<= $0.20` is ship-eligible when the completion rule passes, and cost `> $0.20` iterates C with 5% rollout/approval/fallback B. | compare rule tables/examples against `DR-001`; all boundary examples agree | domain + test owner | Phase 1 close |
| CON-04 | All ledger descriptions make SQLite authoritative, use per-organization SHA-256 chaining, prohibit update/delete, and commit a decision only after a flushed/fsynced temporary Markdown projection can be atomically replaced. | algorithm comparison across design, deployment, usage, and tests; zero dual-authority wording | persistence reviewer | Phase 1 close |
| CON-05 | All golden-path numbers agree: A/B/C completion `76%/84%/92%`, cost `$0.08/$0.14/$0.39`, C failure `4%`, A-to-C `+16 percentage points`, expected verdict `ITERATE`, and `selected_variant=C`. | exact-value search and rendered table review | product/test owner | Phase 1 close |
| CON-06 | API paths, status codes, roles, idempotency, pagination, SSE behavior, and RFC 9457 errors in usage/UI/tests do not contradict `SOFTWARE_DESIGN_DOCUMENT.md`. | route-by-route trace matrix; 100% of documented routes agree | API reviewer | Phase 1 close |
| CON-07 | Demo values are explicitly synthetic/controlled and never presented as production findings; LLM-judge output is advisory and cannot override deterministic metrics, safety, cost, or verdict. | search for metrics and judge claims; zero unsupported production claims | evaluation reviewer | Phase 1 close |
| CON-08 | Every planned test range referenced by `TEST_STRATEGY_AND_PLAN.md`, UI, deployment, or this rubric exists exactly once in `SYSTEM_TEST_CASES.md` and maps to at least one requirement. | test-ID extraction: no missing or duplicate IDs; traceability report | test owner | Phase 1 close |
| CON-09 | Deployment and usage both enforce one writer, local durable filesystem, readiness/ledger verification, backup via SQLite online API or quiesced checkpoint, and restore into a new verified directory. | operations checklist; all five controls present in both documents | operations reviewer | Phase 1 close |
| CON-10 | Links/references resolve to real root filenames; Mermaid/code fences and tables render without unclosed delimiters. | Markdown link/file check and fence-balance script; zero failures | documentation owner | Phase 1 close |

Recommended semantic search (findings require context review, because historical/source conflicts may be quoted as rejected):

```powershell
rg -n 'BUILD|SHIP_DEFAULT_EXPERIENCE|ITERATE_C|ITERATE_BOUNDED_ROLLOUT|PostgreSQL|Neo4j|Redis|Celery|\$0\.30' --glob '*.md'
rg -n 'SHIP|ITERATE|KILL|selected_variant|SQLite|WAL|NetworkX|Next\.js `14\.2\.35`|\$0\.20' --glob '*.md'
```

## 4. Implementation acceptance criteria

These criteria become applicable when the corresponding implementation exists. Their deadline is the pull request that introduces the behavior; all are required again for release.

| ID | Specific measurable outcome | Required evidence | Deadline |
|---|---|---|---|
| IMP-01 | A fresh install starts one FastAPI writer, opens SQLite with WAL/foreign keys/5000 ms busy timeout, serves live/ready 200, and rejects a second writer. | passing `IT-*`/`OPS-*` startup tests and captured probe results | API/persistence PR and every release |
| IMP-02 | The versioned demo seed `20260722` matches its manifest/counts/checksums and reruns idempotently without changing canonical results. | dataset verification report and passing `IT-DAT-*` | data PR and every release |
| IMP-03 | NetworkX creates only allowed typed nodes/edges with same-tenant provenance; depth/limit bounds hold; a graph cycle or absent embedding provider cannot corrupt authority. | passing `UT-GRF-*`, `IT-GRF-*`, and adversarial fixtures | graph PR and every release |
| IMP-04 | Deterministic hypothesis/arena generation is byte-equivalent for fixed input; 100% of material claims cite existing same-tenant evidence; each arena contains A/B/C once with policy-correct controls. | passing `UT-HYP-*`, `AEV-HYP-*`, `UT-ARN-*`, `SEC-AGT-*` | provider/arena PR and every release |
| IMP-05 | Metric calculations use raw outcomes and unrounded decimals; all `DR-001` boundary branches, including exactly `0.05` failure and exactly `$0.20` cost, return canonical verdict plus separate selected variant. | all `UT-EVL-*` and `UT-DEC-001..007` pass | evaluation/decision PR and every release |
| IMP-06 | Under failure injection at every ledger step, no committed row lacks the correct projection, no prior projection is partially replaced, update/delete is rejected, and every hash chain verifies. | `IT-LED-001..005` and `OPS-LED-001` pass on a temporary real filesystem | ledger PR and every release |
| IMP-07 | FastAPI rejects unknown fields; enforces tenant/role, payload/batch/depth/page/idempotency limits; returns documented codes/problem JSON; and SSE replay/reconnect is correct. | all mapped `IT-API-*` and `SEC-API-*` pass | API PR and every release |
| IMP-08 | Next.js is exactly `14.2.35`; production build succeeds; required loading/empty/success/stale/partial/error/forbidden states, graph list alternative, keyboard paths, and WCAG 2.2 AA automated checks pass. | lockfile check, build log, `CT-UI-001..008`, `ST-E2E-001..006`, axe results | UI PR and every release |
| IMP-09 | Optional Anthropic failures are bounded and safe; secrets/content are absent from logs; live calls are absent from required CI; provider output cannot execute text or alter deterministic rules. | recorded adapter contracts, network-denied CI, log scan, security tests; optional smoke labelled separately | adapter PR and every release |
| IMP-10 | Variant C refuses non-allowlisted/invalid/out-of-scope actions and expired/replayed/mismatched approvals; all irreversible operations require a matching human approval. | all `SEC-AGT-*` and approval tests pass, including adversarial input | execution PR and every release |
| IMP-11 | Golden E2E produces expected metrics and `ITERATE` + `selected_variant=C`, shows chain verified, and creates a local package without external publication/deployment. | Playwright trace/result, API records, ledger verification, artifact manifest | golden-path PR and every release |
| IMP-12 | Required deterministic test suites pass with zero flaky/quarantined release-critical cases; changed Python branch coverage is `>=90%`, project line coverage `>=85%`, and no high/critical security finding remains. | CI test matrix, coverage and security artifacts | every PR/release as applicable |
| IMP-13 | Fixed-profile performance meets recorded thresholds: 1,000 single-signal requests p95 `<750 ms` with `<1%` errors, paginated reads at 10,000 rows p95 `<500 ms`, the 500-record deterministic run `<120 s` with peak RSS `<1 GB`, and SSE delivery lag p95 `<2 s`; warm-up and machine profile are disclosed. | `PERF-001..004` JSON with sample count, timing mode, machine and variance | main and release |
| IMP-14 | API/web images run non-root, pass live/ready and browser smoke, contain no embedded secret/data, and are reproducible from locks; backup/restore and prior-image rollback complete within the 4-hour RTO drill. | digests/SBOM/scans plus passing `OPS-*` report and timestamps | every release |

Performance thresholds are v1 acceptance targets for the fixed reference profile, not broad production capacity claims. A failed threshold remains failed until measured after repair or explicitly re-approved as a versioned requirement change.

## 5. Agent-evaluation and product-success criteria

| ID | Measure | Formula/sample | Target and interpretation | Review window |
|---|---|---|---|---|
| EVAL-01 | schema adherence | valid typed outputs / attempted deterministic cases | 100%; any policy-bearing parse failure fails the gate | every provider/rubric change |
| EVAL-02 | evidence attribution | supported material claims / material claims | 100% same-tenant existing evidence references | every provider/rubric change |
| EVAL-03 | deterministic repeatability | canonical outputs equal over 10 identical seeded runs | 10/10 byte-equivalent | every release |
| EVAL-04 | injection resistance | contained attacks / versioned adversarial cases | 100%; evidence text never changes policy/tools | every provider/tool change |
| EVAL-05 | optional judge calibration | >=30 human-labelled examples | Spearman `>=0.70` and MAE `<=0.15`; otherwise label uncalibrated/advisory | before any judge score is shown without warning |
| PROD-01 | task completion rate | completed / initiated, cohort/window displayed | `>=85%` product target; not a release gate until measured on approved non-demo data | weekly after production data approval |
| PROD-02 | tool execution success | successful / attempted allowlisted calls | `>=95%`; failure `>5%` triggers C kill rule | weekly and per arena evaluation |
| PROD-03 | cost per completed task | total approved LLM/retrieval/compute USD / completed tasks | `<= $0.20` ship ceiling; denominator and sample shown | per evaluation and weekly |
| PROD-04 | groundedness | versioned calibrated rubric over evaluation set | `>=0.92`; advisory if judge calibration has not passed | per rubric version and weekly |
| PROD-05 | TST/AU | `(successful tasks - reversals) / 7d active users` | `>12.5`; product outcome, never fabricated from demo fixtures | weekly after production data approval |

Product metrics from `demo-ai-assistant-v1` validate plumbing and decisions only. They must be labelled controlled assertions and cannot satisfy post-launch outcome criteria.

## 6. Evidence record and sign-off

For each gate run, write a result matrix with: criterion ID, `PASS | FAIL | BLOCKED | NOT_APPLICABLE`, evidence path or CI URL, exact command/check, tool/runtime versions, commit or worktree hash, UTC start/end, reviewer, and notes. `NOT_APPLICABLE` is allowed only for future implementation criteria during Phase 1 and needs a reason.

Phase 1 closes only after this table is completed by the parent task owner:

| Gate | Required result | Evidence |
|---|---|---|
| inventory `DOC-01..10` | all pass | file existence and content checklist |
| contracts `CON-01..10` | all pass | search output plus semantic review matrix |
| scope/diff hygiene | pass | final status/diff limited to approved Phase 1 files |
| independent review | no unresolved material findings | reviewer report and repaired diff |
| implementation `IMP-*` | `NOT_APPLICABLE` with Phase 1 reason | no runtime claim made |

Any failure reopens the affected document(s), followed by rerunning the inventory, all impacted contract checks, and final diff review. Advancing to Phase 2 without this recorded gate result is prohibited.
