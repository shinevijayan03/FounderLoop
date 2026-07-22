# Current System Architecture

FounderLoop v1 is specified as a local-first modular monolith:

- Next.js 14.2.35 renders the dashboard and five required product views.
- FastAPI exposes versioned contracts and owns the single local writer boundary.
- SQLite/WAL is authoritative; NetworkX is a replayable graph projection.
- A deterministic structured-output provider makes the golden path credential-free; Anthropic is optional.
- Decisions use overall `SHIP | ITERATE | KILL`, a separate selected variant, per-variant dispositions, a SQLite SHA-256 chain, and an atomic `DECISIONS.md` projection.
- The canonical Variant C ship cost ceiling is USD 0.20; equality at 5% failure is allowed.

The implemented v1 includes strict domain schemas, signal/idempotency/workflow repositories,
evidence projection, hypothesis and Arena engines, deterministic evaluation and decision
rules, a fail-closed immutable ledger, a cross-process writer lock, redaction before
signal persistence, redacted flight events, bounded request bodies, safe execution
packages, a complete offline golden path, a versioned FastAPI surface, and the five-view
web UI over an explicitly labelled synthetic fixture.

Workflow mutation routes persist durable queued placeholders but do not run an asynchronous
worker or SSE replay service. Production OIDC/RBAC and connectors remain out of scope. The
authoritative design detail is in `ARCHITECTURE.md`, `SOFTWARE_DESIGN_DOCUMENT.md`, and
`WHAT_WE_DID_NOT_BUILD.md`.
