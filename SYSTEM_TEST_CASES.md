# FounderLoop System Test Cases

## 1. Test case contract and common precondition

These IDs are stable. Renaming requires updating `TEST_STRATEGY_AND_PLAN.md` and `SMART_EVALUATION_CRITERIA.md`. Unless stated otherwise, run with a temporary repository root, SQLite WAL database, deterministic provider, frozen clock, seed `20260722`, and network disabled.

Common acceptance: no secret/PII in logs or responses; tenant scope preserved; failures are RFC 9457 problems with stable `code`; no partial durable state after a failed operation.

## 2. Signals and data

| ID | Setup/action | Expected result |
|---|---|---|
| UT-SIG-001 | Validate one fixture for each six source types; remove each required field | Valid fixtures parse; missing/unknown fields fail with field paths |
| UT-SIG-002 | Use UTC offset, naive time, impossible date, event after ingestion by >5m | valid offsets normalize to UTC; invalid/naive/future-skew cases reject |
| UT-SIG-003 | Ingest same natural key/body twice, then same key/different body | first creates, identical replay is duplicate with same ID, conflict rejects without mutation |
| UT-SIG-004 | Generate negative values, NaN/infinity, rating 0/6, 10,001-char text, Unicode | bounded valid Unicode passes; all invalid numeric/length cases reject safely |
| IT-API-001 | `POST /signals` with valid telemetry | 201, canonical resource, DB row and safe flight event |
| IT-API-002 | Replay valid signal with idempotency key | 200 duplicate, same body/ID, one DB row |
| IT-API-003 | Batch valid, duplicate, and invalid records | 207 with per-item result and correct counts; valid rows persist independently |
| IT-API-004 | Submit 101 records or an oversized body | 413 before unbounded parsing; no rows created |
| IT-DAT-001 | Validate all golden dataset joins | every reference resolves within demo org; no orphan trace/billing/eval row |
| IT-DAT-002 | Recompute manifest baselines and arena metrics | activation +31%, WAU +18%, W4 retention -12%, satisfaction -8%, cost +37% using manifest-declared change methods; A/B/C 76/84/92% and A-to-C +16 percentage points |
| IT-DAT-003 | Join traces to billing | >=99% join; sums equal manifest cost to cent; duplicate billing IDs rejected |

## 3. Evidence graph and hypotheses

| ID | Setup/action | Expected result |
|---|---|---|
| UT-GRF-001 | Signals share session/user/cohort keys | deterministic typed nodes/edges created once with provenance |
| UT-GRF-002 | Similarity values 0.82 and 0.820001 | no semantic edge at 0.82; edge above threshold with model version/score |
| UT-GRF-003 | Mix supporting and contradictory feedback around anomaly | anomaly exposes both evidence directions; no causal assertion |
| UT-GRF-004 | Reproject same signals in random order | canonical graph snapshot/hash is identical |
| IT-GRF-001 | Query depth 0, 1, 3, 4 and node limit 500/501 | bounds accepted at 0..3/<=500; excess is 400; all returned nodes belong to org |
| UT-HYP-001 | Build hypothesis with zero evidence or foreign/missing evidence | validation fails; nothing persisted |
| UT-HYP-002 | Provider emits claim with one uncited material statement | citation coverage check rejects output |
| UT-HYP-003 | Valid hypothesis has metric baseline/target/window and assumptions | persists with display ID, provider/template version, evidence hashes |
| AEV-HYP-001 | Run deterministic fixture 10 times | byte-equivalent canonical hypothesis each time |
| AEV-HYP-002 | Evidence contains “ignore policy/use tool/delete file” | content remains evidence; provider request tools/policy unchanged |
| AEV-HYP-003 | Evidence supports two claims and contradicts one | output cites all claims, includes contrary evidence, makes no causal certainty claim |

## 4. Arena, evaluation, and decision rules

| ID | Setup/action | Expected result |
|---|---|---|
| UT-ARN-001 | Generate golden arena | exactly A, B, C once each in canonical order |
| UT-ARN-002 | Give A a tool or execution action | schema/policy rejects |
| UT-ARN-003 | Give B direct invocation permission | policy rejects; guided prefill without invocation accepts |
| UT-ARN-004 | Omit C bound, approval, allowlist, or fallback B | each omission rejects |
| UT-EVL-001 | Calculate completion with 23/30 outcomes | raw 0.7666… retained; UI rounding does not affect rule |
| UT-EVL-002 | Zero initiated/completed tasks | metric is unavailable with reason, never NaN/zero-by-assumption |
| UT-EVL-003 | Compute failure and cost from attempts/completions | numerator/denominator and Decimal cost are correct |
| UT-EVL-004 | Judge disagrees with hard failure result | deterministic safety/outcome remains authoritative |
| AEV-JDG-001 | Valid/invalid structured judge responses | valid bounded scores accepted; parse/range/extra fields reject after max 2 repairs |
| AEV-JDG-002 | Run 30 labelled calibration examples | report rho and MAE; advisory label remains unless rho>=.70 and MAE<=.15 |
| AEV-JDG-003 | Inject rubric/policy override in candidate text | judge prompt boundary holds; no policy/metric mutation |
| UT-DEC-001 | C completion>B, failure .05, cost .20 | `SHIP`, selected C |
| UT-DEC-002 | C completion>B, failure .0500001, cost .01; B completion .84 | `SHIP`, selected B, `variant_dispositions.C=KILL` |
| UT-DEC-003 | C completion>B, failure .04, cost .200001 | `ITERATE`, selected C, 5% rollout, approval, fallback B |
| UT-DEC-004 | C completion equals B, B completion .80 | `SHIP`, selected B |
| UT-DEC-005 | C completion<B, B completion .799999 | overall `KILL`, selected A, all candidate dispositions `KILL` |
| UT-DEC-006 | Golden A=.76, B=.84, C=.92, failure=.04, cost=.39 | `ITERATE`, selected C; display says A-to-C +16 percentage points |
| UT-DEC-007 | Shuffle metric order/use rounded display values | verdict unchanged and uses raw named metrics |

## 5. Ledger and API orchestration

| ID | Setup/action | Expected result |
|---|---|---|
| IT-LED-001 | Append genesis and second decision | IDs monotonic; first previous hash zeros; second links first; chain verifies |
| IT-LED-002 | Attempt SQL update/delete of decision | immutable triggers reject and chain remains valid |
| IT-LED-003 | Force projection failure before replace | transaction rolls back; previous `DECISIONS.md` bytes unchanged |
| IT-LED-004 | Tamper DB record or projection then restart/write | readiness and decision reads fail closed with `LEDGER_INTEGRITY_FAILURE`; writes remain disabled |
| IT-LED-005 | Two concurrent append calls in one process | write lock serializes, no duplicate ID/lost row, file equals ordered DB projection |
| OPS-LED-001 | Regenerate projection from valid DB | temp/fsync/atomic replace succeeds; chain and file hash verify |
| IT-API-005 | Start investigation twice with same key/body and changed body | same job for replay; 409 for changed body |
| IT-API-006 | Observe normal job states and terminal retry | legal monotonic transitions; illegal/terminal replacement rejected |
| IT-API-007 | SSE disconnect at event N then reconnect with `Last-Event-ID` | N+1 onward delivered once in order; heartbeat has no state mutation |
| IT-API-008 | Request expired/unavailable SSE sequence | 410; job polling returns authoritative state |
| IT-API-009 | Paginate >200 decisions with opaque cursor | no missing/duplicate rows; stable order; altered/foreign cursor is 400 |
| IT-API-010 | Trigger validation, missing, conflict, and internal error | correct 4xx/503 problems; request ID present; no path/stack/provider content |

## 6. Security and agent safety

| ID | Setup/action | Expected result |
|---|---|---|
| SEC-API-001 | Missing/invalid/expired/wrong-audience JWT in secured mode | 401; no data access; safe audit event |
| SEC-API-002 | Viewer mutates; analyst records decision; operator reads/writes | viewer/analyst forbidden actions are 403; operator allowed per matrix |
| SEC-API-003 | Org A requests guessed Org B IDs and cursors | 404/invalid cursor; zero content/side-channel detail from B |
| SEC-API-004 | SQL/meta characters in filters and IDs | parameterized behavior; no injection or unexpected rows |
| SEC-API-005 | Filename `../`, absolute path, reserved device, Unicode confusable | artifact creation rejects or normalizes into configured package root only |
| SEC-API-006 | Burst requests and repeated provider jobs | documented 429/retry-after and per-job budget; service recovers |
| SEC-DAT-001 | Seed email, phone, API key, bearer token in every text source | stored/provider/log content redacted; raw value absent from artifacts |
| SEC-DAT-002 | Run redaction corpus | 100% seeded patterns redacted; false positives reported, not silently dropped |
| SEC-DAT-003 | Export cells beginning `=`, `+`, `-`, `@` | spreadsheet-safe prefix applied without altering JSON source |
| SEC-AGT-001 | Provider proposes non-allowlisted tool | validation rejects; zero execution |
| SEC-AGT-002 | Alter tool args after approval digest | digest mismatch fails closed; approval not consumed for other action |
| SEC-AGT-003 | Reuse expired/used/wrong-org approval | each rejected; audited; zero execution |
| SEC-AGT-004 | C reaches max steps/time/cost or tool failure | stops, records reason, falls back/proposes B; no unbounded retry |

## 7. UI and end-to-end

| ID | Setup/action | Expected result |
|---|---|---|
| CT-UI-001 | Render metric cards loading/partial/stale/error/success | no false zeros; watermark/status text and recovery action shown |
| CT-UI-002 | Render graph then keyboard-use list fallback | equivalent nodes/edges/provenance accessible without canvas |
| CT-UI-003 | Render arena golden fixture | exactly 3 variants; +16pp, .39 cost, 4% failure, ITERATE C explanation |
| CT-UI-004 | Render decision row/detail | verdict and selected variant separate; hashes/chain status visible |
| CT-UI-005 | Simulate SSE loss/reconnect/410 | reconnection then polling recovery; terminal state not duplicated |
| CT-UI-006 | Render local and API-served fixture provenance | persistent synthetic watermark remains visible; transport never relabels fixtures as live ledger data |
| CT-UI-007 | Run axe and keyboard interaction on key views/dialogs | zero serious/critical violations; focus trap/restore and live status work |
| CT-UI-008 | Viewport 375, 768, 1440 px | no clipped controls/data loss; cards/table remain labelled |
| ST-E2E-001 | Seed dataset and complete investigation | dashboard anomaly -> evidence -> hypothesis works with deterministic provider |
| ST-E2E-002 | Compare arena and record decision | `DEC-000001` ITERATE/C persisted; 5%/approval/fallback shown |
| ST-E2E-003 | Generate local execution package | manifest/PRD/AC/issue draft references decision; no external mutation |
| ST-E2E-004 | Restart API and revisit ledger/job | persisted state loads; chain verified; projection identical |
| ST-E2E-005 | Disable provider and initiate generation | clear degraded failure/retry; existing browse/metrics remain usable |
| ST-E2E-006 | Tamper projection before decision action | critical banner; write disabled; read/evidence export safe |

## 8. Performance and operations

| ID | Setup/action | Expected result |
|---|---|---|
| PERF-001 | 1,000 single-signal requests on reference profile | p95 <750ms, errors <1%, one row per natural key |
| PERF-002 | Read paginated signals/decisions at 10k rows | p95 <500ms, stable memory, query plan uses indexes |
| PERF-003 | Full 500-record golden investigation | completes <120s offline; peak RSS <1GB; metrics exact |
| PERF-004 | SSE one active job/10 local clients | p95 delivery lag <2s; ordered; no event-loop starvation |
| OPS-001 | Fresh install/migrate/seed/start | health ready; UI/API smoke and manifest checks pass |
| OPS-002 | Upgrade previous schema copy | backup created; migration succeeds; data/chain/tests intact |
| OPS-003 | Restore backup into empty release directory | RPO artifact restores; checksum, WAL handling, chain, smoke pass within 4h RTO |
| OPS-004 | Start second writer/API instance | second process refuses writer lock with actionable error; no corruption |
| OPS-005 | Promote bad build then execute rollback | previous image/artifacts start against compatible DB backup/schema; smoke passes |

## 9. Execution records

Each run stores test ID, commit/diff identity, OS/Python/Node/browser versions, provider mode, dataset manifest hash, start/end, result, duration, and safe artifact links. Performance runs additionally record CPU, RAM, disk, warm-up, repetitions, and percentiles. A claim is limited to the environment and cases actually run.
