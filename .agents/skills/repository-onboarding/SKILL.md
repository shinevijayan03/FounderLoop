---
name: repository-onboarding
description: Map an unfamiliar repository before implementation. Use for new projects, large unfamiliar modules, or when architecture and test commands are not yet known. Do not use for tiny isolated edits with obvious ownership.
---

# Objective
Build the smallest sufficient map of the repository.

# Procedure
1. Inspect Git state without modifying it.
2. Identify languages, package managers, entry points, and build/test manifests.
3. Locate the implementation and tests relevant to the task.
4. Trace important callers, dependencies, and runtime boundaries.
5. Identify canonical setup, run, test, lint, type-check, and build commands from repository evidence.
6. Record only durable findings in memory when they will matter later.

# Output
Return:
- relevant architecture;
- relevant files;
- canonical commands;
- risks and unknowns;
- recommended next agent or skill.

# Stop condition
Stop when the parent has enough evidence to plan the task.
