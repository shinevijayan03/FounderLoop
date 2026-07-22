from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def repo_root() -> Path:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        )
        return Path(out.strip()).resolve()
    except Exception:
        return Path.cwd().resolve()


ROOT = repo_root()


def load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def config() -> dict:
    return load_json(ROOT / ".codex" / "quality-gates.json", {})


def requirements() -> dict:
    return load_json(ROOT / ".codex" / "state" / "task-requirements.json", {})


def git(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def changed_files() -> list[str]:
    names = set()
    has_head = git(["rev-parse", "--verify", "HEAD"]).returncode == 0
    for args in (["diff", "--name-only", "HEAD"], ["ls-files", "--others", "--exclude-standard"]):
        p = git(args)
        if p.returncode == 0:
            names.update(
                line.strip().replace("\\", "/") for line in p.stdout.splitlines() if line.strip()
            )
    if not has_head:
        p = git(["ls-files"])
        if p.returncode == 0:
            names.update(
                line.strip().replace("\\", "/") for line in p.stdout.splitlines() if line.strip()
            )
    return sorted(names)


def run_command(command: str, timeout: int = 900) -> dict:
    p = subprocess.run(
        command, cwd=ROOT, shell=True, capture_output=True, text=True, timeout=timeout
    )
    return {
        "command": command,
        "returncode": p.returncode,
        "stdout_tail": p.stdout[-8000:],
        "stderr_tail": p.stderr[-8000:],
    }


def command_exists(name: str) -> bool:
    return shutil.which(name) is not None


def package_scripts() -> dict:
    path = ROOT / "package.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("scripts", {})
    except Exception:
        return {}


def result(name: str, status: str, summary: str, details: Any = None) -> dict:
    return {"gate": name, "status": status, "summary": summary, "details": details or {}}
