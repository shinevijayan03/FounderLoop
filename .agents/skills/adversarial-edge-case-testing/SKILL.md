---
name: adversarial-edge-case-testing
description: Design adversarial and edge-case validation for APIs, data pipelines, ML systems, UIs, and agentic workflows. Use when robustness matters beyond happy-path regression tests.
---

# Consider
- empty and malformed input;
- duplicates and missing values;
- extreme values and boundaries;
- partial failure and timeouts;
- concurrency and ordering;
- stale state;
- unseen categories;
- GPU unavailable or OOM;
- adversarial tool/model inputs;
- corrupted or contradictory evidence.

Prioritize cases capable of causing silent wrong behavior.
