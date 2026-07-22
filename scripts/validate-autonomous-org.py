from __future__ import annotations

import json
import py_compile
import subprocess
import tomllib
from pathlib import Path

EXPECTED_AGENTS = 8
EXPECTED_SKILLS = 15
EXPECTED_GATES = 6


def root() -> Path:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        )
        return Path(out.strip()).resolve()
    except Exception:
        return Path(__file__).resolve().parents[1]


def main() -> int:
    repo = root()
    errors = []

    required = [
        "AGENTS.md",
        "CODEX.md",
        ".codex/config.toml",
        ".codex/hooks.json",
        ".codex/quality-gates.json",
    ]
    for rel in required:
        if not (repo / rel).exists():
            errors.append(f"Missing required file: {rel}")

    agents = list((repo / ".codex" / "agents").glob("*.toml"))
    skills = list((repo / ".agents" / "skills").glob("*/SKILL.md"))
    gates = list((repo / ".codex" / "quality-gates").glob("gate_*.py"))

    if len(agents) != EXPECTED_AGENTS:
        errors.append(f"Expected {EXPECTED_AGENTS} agents, found {len(agents)}")
    if len(skills) != EXPECTED_SKILLS:
        errors.append(f"Expected {EXPECTED_SKILLS} skills, found {len(skills)}")
    if len(gates) != EXPECTED_GATES:
        errors.append(f"Expected {EXPECTED_GATES} gate modules, found {len(gates)}")

    for path in [repo / ".codex" / "config.toml", *agents]:
        try:
            tomllib.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid TOML {path.relative_to(repo)}: {exc}")

    for path in [
        repo / ".codex" / "hooks.json",
        repo / ".codex" / "quality-gates.json",
        repo / ".codex" / "state" / "task-requirements.json",
        repo / "agent-os" / "contracts" / "subagent-output.schema.json",
    ]:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON {path.relative_to(repo)}: {exc}")

    for path in skills:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---") or "\nname:" not in text or "\ndescription:" not in text:
            errors.append(f"Skill front matter incomplete: {path.relative_to(repo)}")

    for path in (
        list((repo / ".codex" / "hooks").glob("*.py"))
        + list((repo / ".codex" / "quality-gates").glob("*.py"))
        + list((repo / "scripts").glob("*.py"))
    ):
        try:
            py_compile.compile(str(path), doraise=True)
        except Exception as exc:
            errors.append(f"Python syntax error {path.relative_to(repo)}: {exc}")

    if errors:
        print("VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    print("VALIDATION PASSED")
    print(f"- Agents: {len(agents)}")
    print(f"- Skills: {len(skills)}")
    print(f"- Quality gates: {len(gates)}")
    print("- TOML/JSON parsed successfully")
    print("- Python hook/gate/script files compiled successfully")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
