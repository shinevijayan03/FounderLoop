# FounderLoop

**An evidence-driven operating system for product decisions in AI-native teams.**

FounderLoop turns fragmented product feedback, behavioral telemetry, agent traces,
evaluation results, and unit economics into one auditable loop: evidence-bound
hypotheses, controlled A/B/C prototype comparisons, deterministic decisions, and
execution-ready delivery packages.

Most product systems record what teams shipped. FounderLoop records *why* a team
should ship, iterate, or kill an idea—and preserves the evidence, policy, and
causal trace behind that decision.

> The bundled data and outcomes are deterministic synthetic demo evidence. They
> validate the operating system and its contracts; they are not production product
> findings.

## Why FounderLoop

AI product teams can generate prototypes faster than they can evaluate them.
Signals live in separate tools, agent behavior is hard to reconstruct, and attractive
demos can outrun cost, reliability, and grounding evidence. FounderLoop makes the
decision process a first-class, testable artifact.

```text
SIGNALS -> EVIDENCE -> HYPOTHESIS -> ARENA A/B/C -> EVALUATION
        -> DECISION LEDGER -> EXECUTION PACKAGE -> LEARN
```

The operating contract is intentionally strict:

- Every hypothesis cites the canonical signals that support it.
- Each Arena compares a prompt-only baseline, a guided workflow, and a bounded agent.
- The Decision Engine applies versioned thresholds; it does not invent a favorable story.
- `SHIP`, `ITERATE`, and `KILL` are overall verdicts; the selected variant is separate.
- Variant C requires an approval boundary for consequential actions.
- Decisions are stored in SQLite and projected atomically to a hash-verifiable ledger.
- The Product Flight Recorder preserves a redacted causal timeline across the loop.

## Reference outcome

The offline golden path models an AI assistant with declining retention and rising
cost despite stronger activation. It ingests a versioned synthetic dataset, finds
13 context-switch complaints among 21 negative-feedback records, generates an
evidence-bound hypothesis, compares three variants, and records `DEC-000047`.

| Variant | Mode | Completion | Cost/completed task | Agent failure |
|---|---|---:|---:|---:|
| A | Prompt only | 76% | $0.08 | 0% |
| B | Guided workflow | 84% | $0.14 | 0% |
| C | Bounded agent | 92% | $0.39 | 4% |

The result is `ITERATE` on Variant C with a 5% rollout, an approval requirement,
and Variant B as the fallback. The 16-point A-to-C completion gain is real within
the fixture, but C remains above the canonical $0.20 ship ceiling.

## Architecture

FounderLoop is a local-first modular monolith. The split is deliberate: one process
owns writes and policy; projections and interfaces can be replaced without changing
the domain contracts.

```mermaid
flowchart LR
    D["Versioned synthetic signals"] --> API["FastAPI writer boundary"]
    API --> DB[("SQLite / WAL authority")]
    DB --> G["NetworkX evidence projection"]
    G --> H["Hypothesis engine"]
    H --> A["Prototype Arena A / B / C"]
    A --> E["Deterministic evals and rubric"]
    E --> R["Decision rules"]
    R --> L["Hash-chained decision ledger"]
    R --> P["Execution package builder"]
    API --> W["Next.js dashboard"]
    G --> W
    L --> W
    T["Redacted Flight Recorder"] --> W
```

| Layer | Technology | Authority |
|---|---|---|
| Web | Next.js 14, React, Tailwind, Radix UI, Recharts | Read model and interaction surface |
| API | FastAPI, strict Pydantic contracts | Versioned mutation boundary |
| Domain | Pure Python modules | Models, policy, orchestration |
| Persistence | SQLite in WAL mode | Signals, idempotency, decision chain |
| Graph | NetworkX | Replayable evidence projection |
| Evaluation | Deterministic rubric with optional provider port | Comparable, reproducible scoring |
| Telemetry | Redacted Product Flight Recorder | Causal stage timeline |

The full design is documented in [ARCHITECTURE.md](ARCHITECTURE.md) and
[SOFTWARE_DESIGN_DOCUMENT.md](SOFTWARE_DESIGN_DOCUMENT.md).

## Metric framework

FounderLoop optimizes for **evidence-to-decision lead time under quality constraints**.
The demo makes five product movements explicit—activation, weekly active use,
W4 retention, satisfaction, and unit cost—then evaluates prototype completion,
failure, groundedness, and cost per completed task under one frozen dataset and
rubric. The canonical ship constraints are:

- cost per completed task: at most **$0.20**;
- bounded-agent failure: at most **5%**;
- grounded evidence and valid samples are mandatory;
- cost or safety failures cannot be hidden by completion gains.

## Quickstart

Prerequisites: Python 3.11+, Node.js 20.9+, and npm. Docker is optional.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm --prefix apps/web ci

# Run the complete deterministic product loop.
.venv\Scripts\founderloop-demo.exe `
  --dataset-dir datasets/demo_ai_assistant `
  --state-dir .founderloop/demo

# API: http://127.0.0.1:8000/docs
$env:FOUNDERLOOP_DATABASE_PATH = ".founderloop/api.sqlite3"
$env:FOUNDERLOOP_LEDGER_PATH = ".founderloop/DECISIONS.md"
.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000

# In a second terminal: UI at http://127.0.0.1:3000/dashboard
$env:FOUNDERLOOP_API_URL = "http://127.0.0.1:8000"
npm --prefix apps/web run dev
```

### macOS / Linux

```bash
python -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
npm --prefix apps/web ci
.venv/bin/founderloop-demo \
  --dataset-dir datasets/demo_ai_assistant \
  --state-dir .founderloop/demo
```

Rerunning the demo with the same seed and state directory is safe: signals and the
decision use deterministic identities and idempotency keys. No external network
call, issue creation, deployment, or production mutation occurs.

## Verify the system

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check founderloop apps/api tests evals
.venv\Scripts\python.exe -m mypy founderloop apps/api
npm --prefix apps/web run lint
npm --prefix apps/web run typecheck
npm --prefix apps/web run test:unit -- --run
npm --prefix apps/web run build
```

The test suite covers domain validation, tenant isolation, idempotency conflicts,
evidence provenance, graph replay, hypothesis grounding, Arena constraints,
decision thresholds, ledger tamper detection, safe package paths, redaction, API
problem responses, deterministic judge behavior, and the end-to-end golden path.

## Golden Path: two-day demo

**Day 1 — evidence and framing**

1. Run the CLI once and open the generated `.founderloop/demo/DECISIONS.md`.
2. Start the API and UI, then inspect `/dashboard` for the product movement summary.
3. Open `/evidence`; select nodes and verify every claim has provenance.
4. Explain the evidence-bound hypothesis: context switching is depressing completion.

**Day 2 — compare, decide, and package**

1. Open `/arena/HYP-000001` and compare Variants A, B, and C.
2. Show why a 16-point completion gain is insufficient for an unconditional ship.
3. Open `/recorder/golden-path-20260722` to reconstruct the causal stages.
4. Open `/decisions`, inspect `DEC-000047`, and verify its policy rationale.
5. Review `.founderloop/demo/packages/` for the generated PRD, acceptance criteria,
   issue draft, and rollout specification.
6. Run the CLI again. The ledger must still contain one valid record and the
   canonical result must remain byte-equivalent.

## API surface

Health and demo routes:

- `GET /health/live`
- `GET /health/ready`
- `GET /api/v1/demo/golden-path`

Versioned workflow routes:

- `POST/GET /api/v1/signals`
- `POST /api/v1/signals/batch`
- `POST /api/v1/investigations`
- `POST /api/v1/hypotheses`
- `POST /api/v1/arenas`
- `POST/GET /api/v1/decisions`

Mutating integrations are modeled as local execution artifacts. GitHub, deployment,
and external LLM adapters are not activated by the bundled demo.

## Containers

```bash
docker compose up --build
```

The reference Compose file publishes both services on `127.0.0.1` only. It uses a
development principal and must not be exposed to a LAN or the internet.

This starts the API on port 8000 and the dashboard on port 3000 with a persistent
named volume for local state. Container definitions are provided and CI builds them;
the current development machine did not have Docker available, so local container
runtime verification is intentionally not claimed.

## Repository guide

- `founderloop/` — domain, ports, engines, orchestration, persistence, and telemetry
- `apps/api/` — FastAPI composition root and versioned routes
- `apps/web/` — Next.js dashboard and five required views
- `datasets/demo_ai_assistant/` — checksummed deterministic synthetic fixtures
- `tests/` and `evals/` — regression, security, integration, and agent-eval contracts
- `memory/` — durable architecture, baselines, and handoff evidence
- `*.md` at root — specification, V&V, deployment, usage, and product records

## Security and production status

The backend validates strict schemas, scopes stored signals by organization, enforces an
8 MiB request ceiling plus batch/transcript bounds, redacts supported secret/PII patterns
before signal persistence, rejects unsafe package paths, and keeps the demo offline. The
dashboard's API endpoint serves a clearly labelled synthetic fixture; it is not presented
as current ledger state. This repository is a portfolio-grade local reference, not a
production multi-tenant service.

The specification pins Next.js 14.2.35. Current npm advisory data includes a
high-severity advisory affecting that line, while npm's automated remediation moves
to the contract-breaking Next 16 line. Until the frontend is upgraded and requalified,
do not expose it as a production internet service. See
[WHAT_WE_DID_NOT_BUILD.md](WHAT_WE_DID_NOT_BUILD.md) for the full boundary record.

## Documentation

- [PRODUCT_THESIS.md](PRODUCT_THESIS.md) — category thesis and strategic wager
- [PRD.md](PRD.md) — implemented v1 product contract
- [USAGE_DOCUMENTATION.md](USAGE_DOCUMENTATION.md) — operator/developer manual
- [TEST_STRATEGY_AND_PLAN.md](TEST_STRATEGY_AND_PLAN.md) — verification model
- [DEPLOYMENT_PLAN.md](DEPLOYMENT_PLAN.md) — environment and release design
- [PHASE_STATUS.md](PHASE_STATUS.md) — evidence-backed delivery status

## License

MIT. See [LICENSE](LICENSE).
