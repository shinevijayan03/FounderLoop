---
name: agentic-ai-evaluation
description: Design and execute evals for tool-using or agentic AI systems, covering task success, tool behavior, grounding, recovery, policy, latency, cost, and trajectory efficiency.
---

# Evaluate layers
1. Final task success.
2. Tool selection.
3. Tool argument correctness.
4. State-transition correctness.
5. Grounding and evidence attribution.
6. Recovery from tool/model failure.
7. Policy compliance and catastrophic-action prevention.
8. Latency, token/compute cost, and unnecessary steps.

Prefer deterministic assertions where possible.
Use model judges only for genuinely semantic properties and validate judge reliability.
