from __future__ import annotations

from common import ROOT, config, package_scripts, result, run_command


def auto_commands() -> list[str]:
    commands = []
    scripts = package_scripts()
    if "lint" in scripts:
        commands.append("npm run lint")
    if "typecheck" in scripts:
        commands.append("npm run typecheck")
    elif "type-check" in scripts:
        commands.append("npm run type-check")

    pyproject = ROOT / "pyproject.toml"
    if pyproject.exists():
        text = pyproject.read_text(encoding="utf-8", errors="ignore")
        if "[tool.ruff" in text:
            commands.append("python -m ruff check .")
        if "[tool.mypy" in text:
            commands.append("python -m mypy .")
    return commands


def run() -> dict:
    cfg = config().get("gates", {}).get("code_quality", {})
    commands = list(cfg.get("commands", []))
    if cfg.get("auto_detect", True):
        for cmd in auto_commands():
            if cmd not in commands:
                commands.append(cmd)

    if not commands:
        return result(
            "code_quality",
            "warn",
            "No code-quality command configured or auto-detected. "
            "Configure `.codex/quality-gates.json`.",
        )

    outputs = [run_command(cmd) for cmd in commands]
    failed = [o for o in outputs if o["returncode"] != 0]
    if failed:
        return result(
            "code_quality",
            "fail",
            f"{len(failed)} code-quality command(s) failed.",
            {"runs": outputs},
        )
    return result(
        "code_quality", "pass", f"{len(outputs)} code-quality command(s) passed.", {"runs": outputs}
    )


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
