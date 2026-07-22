---
name: security-review
description: Review code changes for concrete security risks involving trust boundaries, secrets, auth, user-controlled inputs, files, commands, network calls, deserialization, or external tools.
---

# Procedure
1. Map inputs and trust boundaries.
2. Identify privileged operations.
3. Trace user-controlled data into sensitive sinks.
4. Check authn/authz, injection, traversal, SSRF, deserialization, secret handling, and unsafe subprocess use where relevant.
5. Rank findings by exploitability and impact.
6. Recommend the smallest effective remediation.

Do not manufacture vulnerabilities without a plausible attack path.
