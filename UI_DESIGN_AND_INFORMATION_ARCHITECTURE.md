# FounderLoop UI Design and Information Architecture

## 1. Experience principles

FounderLoop is a structured decision workspace, not a chatbot. Every metric must link to evidence, every AI-generated claim must show provenance, and every bounded action must show scope and approval state. Synthetic values are visibly labelled `DEMO DATA`.

The default desktop workspace is information-dense but keyboard accessible. Status uses icon + label + colour; no conclusion relies on colour alone.

## 2. Routes and navigation

| Route | Label | Purpose | Minimum role |
|---|---|---|---|
| `/dashboard` | Overview | TST/AU tree, active anomalies, recent jobs/decisions | viewer |
| `/signals` | Signal Feed | filter sources/cohorts/time and inspect provenance | viewer |
| `/evidence` | Evidence Graph | traverse linked signals, anomalies, cohorts, traces | viewer |
| `/hypotheses/[id]` | Investigation | evidence, assumptions, target, generation status | viewer |
| `/arena/[id]` | Prototype Arena | compare A/B/C and metrics; inspect controls | viewer |
| `/recorder/[sessionId]` | Flight Recorder | intent-to-outcome trace timeline | viewer |
| `/decisions` | Decision Ledger | immutable list, filters, chain status | viewer |
| `/decisions/[id]` | Decision detail | evidence, rule explanation, selected variant, package | viewer |
| `/settings` | Settings | provider status, local/demo labels, export settings | admin |

Primary nav order follows the user mental model: Overview -> Signals -> Evidence -> Arena -> Recorder -> Decisions. Breadcrumbs preserve hypothesis/arena/decision context.

## 3. Component tree

```text
RootLayout
├─ SkipLink
├─ AppShell
│  ├─ SideNavigation
│  ├─ TopBar (OrgContext, DemoBadge, ProviderStatus, UserMenu)
│  └─ RouteOutlet
│     ├─ DashboardPage
│     │  ├─ MetricTree / AnomalyQueue / RecentDecisions / JobStatus
│     ├─ SignalFeedPage
│     │  ├─ SignalFilters / SignalTable / ProvenanceDrawer
│     ├─ EvidencePage
│     │  ├─ GraphCanvas / GraphListFallback / EvidenceInspector
│     ├─ ArenaPage
│     │  ├─ HypothesisSummary / VariantComparison / MetricDetails / ApprovalPanel
│     ├─ RecorderPage
│     │  ├─ Timeline / SpanDetail / CostSummary
│     └─ DecisionsPage
│        ├─ LedgerIntegrityBanner / DecisionTable / DecisionDetailDrawer
└─ ToastRegion / ErrorBoundary
```

Radix UI supplies dialogs, tabs, tooltips, dropdowns, and drawers. Recharts renders metrics. Graph rendering must include a table/list alternative with the same nodes and edges.

## 4. Key wireframes

### Dashboard

```text
┌ FounderLoop ─ DEMO DATA ─ Offline provider ───────────── Org / User ┐
│ Overview  Signals  Evidence  Arena  Recorder  Decisions             │
├─────────────────────────────────────────────────────────────────────┤
│ TST/AU  11.8  target >12.5       [Investigate active anomaly]       │
│ ┌ Product efficiency ┐ ┌ AI quality ┐ ┌ Unit economics ┐           │
│ │ TCR 76% ↓          │ │ Grounded .94│ │ Cost/task .39 ↑│           │
│ │ W4 retention -12%  │ │ Tool fail 4%│ │ p95 2.8s       │           │
│ └────────────────────┘ └─────────────┘ └────────────────┘           │
│ Active evidence-backed anomalies        Recent decisions            │
│ [Retention] 14 signals [Inspect]         DEC-000047 ITERATE C        │
└─────────────────────────────────────────────────────────────────────┘
```

### Evidence graph

```text
┌ Filters: Source [All] Cohort [Enterprise] Window [7d] Search [...] ┐
│ Graph (tab) | Accessible list (tab)             Watermark 10:42 UTC │
├──────────────────────────────────────┬──────────────────────────────┤
│   (Cohort)──OBSERVED_IN──(Anomaly)   │ Evidence inspector           │
│      │                    /          │ Type: Anomaly                │
│   (Signal)──SUPPORTS──(Insight)      │ 14 supporting / 2 contrary  │
│                                      │ [View source provenance]     │
└──────────────────────────────────────┴──────────────────────────────┘
```

### Arena

```text
┌ HYP-000047: Reduce context-switch abandonment  Evidence 14 / 2 ───┐
│ Metric                 A Prompt       B Guided       C Bounded      │
│ Completion             76%            84%            92%            │
│ Gain vs A              baseline        +8pp           +16pp          │
│ Agent failure          N/A             N/A             4%            │
│ Cost/completed task    $0.08           $0.14           $0.39         │
│ Controls               no tools        user click      approval + B  │
│ Rule result            fallback        fallback        ITERATE       │
├─────────────────────────────────────────────────────────────────────┤
│ Selected: C — cost exceeds $0.20 ceiling; stage 5%; fallback B      │
│ [Inspect evidence] [Review approval scope] [Record decision]         │
└─────────────────────────────────────────────────────────────────────┘
```

### Flight Recorder and ledger

```text
Intent → Retrieval → Model → Tool proposal → Approval → Tool → Outcome → Eval → Cost
  ✓         ✓         ✓          ✓          pending

DEC-000047  ITERATE  Selected C  Chain verified
Previous hash …9b2e  Record hash …f031
Rationale | Evidence | Metrics | Guardrails | Execution package
```

## 5. User paths

### Golden path

1. Operator opens Overview and sees retention/satisfaction/cost anomalies with `DEMO DATA` provenance.
2. Selects Investigate; a job progress region announces stages from SSE and survives reconnect.
3. Reviews supporting and contradictory evidence in graph/list form.
4. Opens the generated hypothesis, assumptions, target, and provider metadata.
5. Compares A/B/C; sees A-to-C `+16 percentage points`, C failure 4%, cost $0.39, and exact `DR-001` explanation.
6. Records `ITERATE`, `selected_variant=C`, 5% rollout, approval requirement, fallback B.
7. Opens ledger detail, verifies hash-chain status, and generates a local execution package.

### Degraded paths

- Provider unavailable: browse/metrics remain available; generation action shows retryable status and offline-provider switch guidance.
- SSE disconnected: show `Reconnecting…`, poll job, resume with last event ID; never invent completion.
- Ledger integrity failure: persistent critical banner, decisions remain readable, write controls disabled.
- Empty/no-access/error: dedicated copy and recovery action; never render an empty chart as success.

## 6. Visual tokens

Tailwind tokens are semantic CSS variables. Light and dark themes must meet WCAG 2.2 AA.

| Token | Intended use |
|---|---|
| `--background`, `--surface`, `--surface-raised` | page and cards |
| `--text`, `--text-muted`, `--border` | readable hierarchy |
| `--status-success` | SHIP/verified |
| `--status-warning` | ITERATE/degraded |
| `--status-danger` | KILL/failure/integrity |
| `--status-info` | running/informational |

Use 4px spacing base, 8px radius, visible 2px focus ring, minimum 44x44px pointer targets, tabular numerals for metrics, and restrained motion respecting `prefers-reduced-motion`. Headings follow one `h1` then ordered levels.

## 7. Data presentation rules

- Percentages show numerator/denominator in detail; `pp` is used for absolute percentage-point change.
- Cost shows USD with at least two decimals and dataset window/sample size.
- “AI-generated” and provider/template version appear next to hypotheses, variants, and judge scores.
- Evidence drawer shows source type, occurred time, redaction status, checksum, and link relation; user references remain pseudonymous.
- Ledger rows expose verdict and selected variant separately.
- Loading uses skeletons; no zero value is shown before data arrives. Stale data shows watermark and `Stale` label.

## 8. Accessibility and responsive behavior

Desktop uses a persistent side nav and split panes. Below 1024px the inspector becomes a drawer; below 768px comparison columns become labelled cards while retaining a compact metric table. Graph gestures are optional; all operations work through the list alternative.

Keyboard order follows visual order; dialogs trap focus and restore it; SSE progress uses `aria-live=polite`; critical ledger failure uses `role=alert`; charts have text summaries; icon buttons have accessible names. Automated axe checks plus keyboard/screen-reader exploratory tests are required.

## 9. Component states and test hooks

Every data component implements `loading`, `empty`, `success`, `stale`, `partial`, `error`, and `forbidden` states. Stable selectors use `data-testid` only when accessible roles/names are insufficient. Contract fixtures include success, 422 problem, 503 ledger failure, delayed job, SSE reconnect, and expired approval.

Linked tests are `CT-UI-001..008` and `ST-E2E-001..006`.
