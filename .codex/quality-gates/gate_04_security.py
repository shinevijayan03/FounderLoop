from __future__ import annotations

import re

from common import ROOT, changed_files, config, git, result, run_command

PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "openai_key_like": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "aws_access_key_like": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "generic_secret_assignment": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"\n]{16,}['\"]"
    ),
}


def diff_text(excluded_paths: set[str]) -> str:
    exclusions = [f":(exclude){path}" for path in sorted(excluded_paths)]
    p = git(["diff", "--no-ext-diff", "--unified=0", "HEAD", "--", ".", *exclusions])
    if p.returncode == 0:
        return p.stdout
    documents = []
    for relative_path in changed_files():
        if relative_path in excluded_paths:
            continue
        path = ROOT / relative_path
        try:
            if path.is_file() and path.stat().st_size <= 5_000_000:
                documents.append(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
    return "\n".join(documents)


def run() -> dict:
    cfg = config().get("gates", {}).get("security", {})
    findings = []
    if cfg.get("scan_diff_for_secrets", True):
        excluded_paths = set(cfg.get("secret_scan_excluded_paths", []))
        text = diff_text(excluded_paths)
        for name, pattern in PATTERNS.items():
            if pattern.search(text):
                findings.append(name)

    outputs = [run_command(cmd) for cmd in cfg.get("commands", [])]
    command_failures = [o for o in outputs if o["returncode"] != 0]

    if findings:
        return result(
            "security",
            "fail",
            "Potential secret material detected in the Git diff.",
            {"pattern_types": findings, "command_runs": outputs},
        )
    if command_failures:
        return result(
            "security",
            "fail",
            f"{len(command_failures)} configured security command(s) failed.",
            {"runs": outputs},
        )
    if not outputs:
        return result(
            "security",
            "pass",
            "Built-in diff secret scan passed. No additional security command configured.",
        )
    return result("security", "pass", "Security checks passed.", {"runs": outputs})


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
