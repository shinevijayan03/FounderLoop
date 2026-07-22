# What We Did Not Build

FounderLoop v1 is a complete deterministic reference loop, not a production SaaS. The
cuts below are deliberate: each would add a new trust boundary or obscure whether the
core evidence-to-decision contract actually works.

## No production connectors

There are no live Slack, support desk, data warehouse, billing, or observability
connectors. The repository ships checksummed synthetic signals instead. Production
connectors need OAuth/secret storage, incremental cursors, retention policies, source
deletion semantics, rate limiting, and connector-specific provenance testing.

## No autonomous external mutation

The execution engine writes reviewable artifacts locally. It does not open GitHub issues,
change feature flags, deploy code, email users, or call production tools. Those operations
require separate credentials, approvals, audit controls, retry semantics, and rollback.

## No production identity or tenancy perimeter

Organization scoping is enforced in repository contracts, but login, SSO, RBAC, SCIM,
session management, quotas, and administrative audit are absent. Do not expose this
reference API as a multi-tenant service.

## No distributed data plane

SQLite/WAL is the single local authority and NetworkX is a replayable in-process graph.
We did not add PostgreSQL, pgvector, Neo4j, a queue, distributed workers, leader election,
or cross-region failover. Those are migration options after workload evidence warrants
their operational cost.

## No asynchronous workflow worker or SSE replay service

The versioned workflow mutation routes persist tenant-scoped, idempotent queued-job
placeholders so retries and restarts are deterministic. They do not advance jobs, run a
queue worker, or expose Server-Sent Events replay/heartbeats. The complete golden path is
executed synchronously by the offline CLI; production job state machines and resumable
event delivery remain a separate reliability boundary.

## No production rate limiter or live-ledger dashboard adapter

The API applies an 8 MiB limit before JSON model parsing, bounds batches and transcript
cardinality, and the reference Compose ports are loopback-only. It does not implement
distributed/per-principal rate limits or durable quotas. The five-view dashboard consumes
an explicitly labelled synthetic fixture, including when that fixture is served by the
API; current ledger reads remain a separate integrity-verified endpoint.

## No unrestricted agent runtime

Variant C is a bounded specification with tool allowlists, limits, approval hooks, and a
fallback. The demo never launches a general-purpose agent against external systems. This
keeps the cost, safety, and idempotency boundary testable.

## No live LLM dependency in the golden path

An optional provider port is defined, but the reference loop uses a deterministic
structured provider. It makes repeatability, offline review, and CI possible. Real model
adapters need provider-specific schema recovery, redaction, budgets, latency SLOs, and
evaluation of model/version drift.

## No production claim from synthetic metrics

The 31% activation increase, 18% WAU increase, 12-point retention decline, 8-point
satisfaction decline, 37% cost increase, and Arena outcomes are fixture values. They are
not observations about a real product or evidence that FounderLoop improves decisions.

## No automatic decision override

The system applies a frozen rubric and exposes its rationale. It does not learn new
thresholds from sparse historical outcomes, silently alter policy, or overrule required
human approval. Policy evolution must be versioned and evaluated separately.

## No fully verified container runtime on this workstation

Dockerfiles, Compose, and CI image-build definitions are included. Docker was unavailable
in the delivery environment, so local image build/startup is not claimed. Native Python
and Node verification is the current runtime evidence.

## No production-clear frontend dependency posture

The source specification requires Next.js 14.2.35. Current npm audit data reports a
high-severity advisory affecting the pinned line; npm proposes a breaking Next 16 upgrade.
The local demo remains useful, but an internet-facing release is blocked until the upgrade
is implemented and the UI, adapter, accessibility, and E2E contracts are requalified.
