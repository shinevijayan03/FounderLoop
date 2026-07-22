# L5 Autonomous Engineering Organization

## Employees
| Agent | Accountability | Typical mode |
|---|---|---|
| explorer | Evidence and code-path mapping | Read-only |
| architect | Material design decisions | Read-only |
| implementer | Bounded code changes | Write |
| debugger | Root-cause diagnosis and causal fixes | Write |
| test_engineer | Regression and adversarial validation | Write |
| reviewer | Independent final critique | Read-only |
| security_reviewer | Trust boundaries and exploitability | Read-only |
| gpu_ml_engineer | GPU, performance, ML validity, evals | Write |

## Capability library
The 15 skills live under `.agents/skills/`.
Agents are employees; skills are capabilities. Workflows compose both.

## Six completion gates
1. Scope & diff hygiene
2. Code quality
3. Tests & regression
4. Security
5. Performance & GPU
6. Documentation & memory

## Autonomous completion flow
User request
→ primary Codex lead
→ selective specialists
→ implementation
→ verification
→ independent review
→ repair
→ Stop hook
→ six deterministic gates
→ complete or one automatic repair continuation.

## Why max_depth is 1
The root agent may delegate to specialist employees, but those employees do not recursively create uncontrolled swarms.
This keeps cost, context, write conflicts, and accountability bounded.
