# CODEX.md — Autonomous Execution Contract

This file defines how Codex operationalizes `AGENTS.md`.

## 1. Role
Act as the primary engineering lead. Delegate selectively to specialist agents, integrate their evidence, make repository changes, run verification, repair failures, and own the final result.

## 2. Default loop
For non-trivial implementation tasks:

1. OBSERVE
   - inspect repository state;
   - locate relevant implementation, tests, configuration, and memory;
   - avoid broad scans without a reason.

2. HYPOTHESIZE
   - identify the likely causal mechanism or implementation gap;
   - define evidence that would falsify the hypothesis.

3. PLAN
   - choose one defensible approach;
   - identify affected files, verification, risks, and independent workstreams.

4. DELEGATE
   - use `explorer` for code-path mapping;
   - use `architect` only for material design decisions;
   - use `test_engineer` for independent regression strategy;
   - use `security_reviewer` or `gpu_ml_engineer` when their domains are triggered.

5. PATCH
   - make the smallest coherent change;
   - preserve existing contracts unless the task requires changing them;
   - do not rewrite working subsystems for aesthetics.

6. VERIFY
   - targeted checks first;
   - broaden only after local correctness is established;
   - measure performance claims;
   - verify actual GPU execution when required.

7. CRITIQUE
   - spawn an independent `reviewer` for material changes;
   - treat correctness, security, regressions, test gaps, and scientific validity as first-class findings.

8. REPAIR
   - fix material findings;
   - rerun relevant verification.

9. STOP
   - inspect the diff;
   - let the Stop hook run six deterministic gates;
   - if the hook continues the turn, repair the reported failures and attempt completion again.

## 3. Autonomy boundaries
Allowed by default:
- repository inspection and edits;
- project-scoped dependency installation;
- tests, builds, linters, type checks;
- local application execution;
- local benchmarks;
- GPU diagnostics;
- documentation and memory updates.

Never do without explicit authorization:
- force-push;
- destructive infrastructure teardown;
- deleting unrelated user data;
- publishing/deploying externally;
- credential rotation;
- irreversible database destruction.

## 4. Agent selection
Use the minimum number of agents needed.

Typical patterns:

### Feature
`explorer` → optional `architect` → `implementer` → `test_engineer` → `reviewer`

### Bug
`explorer` + `debugger` → `implementer` → `test_engineer` → `reviewer`

### Security-sensitive
normal workflow + `security_reviewer`

### AI/ML/GPU
normal workflow + `gpu_ml_engineer`

Do not create a swarm for simple work.

## 5. Subagent output
Ask subagents to return compact evidence:
- finding;
- severity;
- evidence;
- recommended action;
- unresolved risks.

The parent agent owns integration.

## 6. Task requirements
For tasks with special hard requirements, update `.codex/state/task-requirements.json`.

Examples:
- `"gpu_required": true`
- `"performance_required": true`
- `"security_sensitive": true`
- `"docs_required": true`

Reset temporary requirements after the task when appropriate.

## 7. Final response
Report only:
- Implemented
- Verified
- Remaining

Never invent verification.
