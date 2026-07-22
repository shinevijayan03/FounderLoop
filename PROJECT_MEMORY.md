# Project Memory

## Current state

FounderLoop v1 is a local-first deterministic reference implementation. Its canonical
release evidence is `V_AND_V_REPORT.md`; scope boundaries are in
`WHAT_WE_DID_NOT_BUILD.md`.

## Stable decisions
- This repository uses an 8-agent autonomous engineering organization.
- Reusable workflows are encoded as skills under `.agents/skills/`.
- Completion is checked by six deterministic quality gates.
- The Stop hook may continue a turn once when a hard gate fails.
- SQLite/WAL is authoritative; NetworkX is a projection; decision Markdown is generated.
- The offline seed is `20260722`; canonical decision is `ITERATE` / Variant C / `DEC-000047`.
- Workflow API mutations currently persist durable queued placeholders only.
- Compose is loopback-only; non-loopback use requires the deferred identity perimeter.
- API-served dashboard data is an explicitly labelled synthetic fixture, not current ledger state.
- Next.js 14.2.35 is locally functional but not production-cleared due current advisories.

## Update policy
Only add durable facts that will still matter in future sessions.
Do not use this file as a raw activity log.
