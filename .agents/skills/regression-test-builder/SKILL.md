---
name: regression-test-builder
description: Create meaningful regression tests for changed behavior or bugs. Use when implementation changes behavior or fixes a defect. Avoid tests that only mirror implementation details.
---

# Test design
- Start from externally observable behavior.
- Make the test fail for the pre-fix defect when feasible.
- Cover the primary path and the smallest relevant boundary cases.
- Keep tests deterministic.
- Avoid mocking away the core behavior.

# Evidence
Report the exact regression protected and the command used to execute the test.
