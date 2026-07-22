from __future__ import annotations

from common import ROOT, config, package_scripts, result, run_command


def auto_commands() -> list[str]:
    commands = []
    scripts = package_scripts()
    if "test" in scripts:
        commands.append("npm test -- --runInBand")
    if (ROOT / "pytest.ini").exists() or (ROOT / "tests").exists():
        commands.append("python -m pytest -q")
    return commands


def run() -> dict:
    cfg = config().get("gates", {}).get("tests", {})
    commands = list(cfg.get("commands", []))
    if cfg.get("auto_detect", True):
        for cmd in auto_commands():
            if cmd not in commands:
                commands.append(cmd)

    if not commands:
        return result(
            "tests",
            "warn",
            "No test command configured or auto-detected. "
            "Add the canonical test command to `.codex/quality-gates.json`.",
        )

    outputs = [run_command(cmd, timeout=1800) for cmd in commands]
    failed = [o for o in outputs if o["returncode"] != 0]
    if failed:
        return result("tests", "fail", f"{len(failed)} test command(s) failed.", {"runs": outputs})
    return result("tests", "pass", f"{len(outputs)} test command(s) passed.", {"runs": outputs})


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
