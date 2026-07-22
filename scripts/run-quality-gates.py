from __future__ import annotations

import runpy
import subprocess
from pathlib import Path


def root() -> Path:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return Path(out.strip()).resolve()
    except Exception:
        # Allows validation/dry-runs before the package has been copied into a Git repository.
        return Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    runpy.run_path(str(root() / ".codex" / "quality-gates" / "run_all.py"), run_name="__main__")
