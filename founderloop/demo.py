"""Public offline FounderLoop golden-path entry point."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from founderloop.application.golden_path import execute_golden_path


def run_golden_path(
    *,
    dataset_dir: str | Path,
    state_dir: str | Path,
    seed: int = 20260722,
    starting_decision_sequence: int = 47,
    network_allowed: bool = False,
) -> Any:
    """Run the deterministic, replay-safe local demo without external mutations."""

    return execute_golden_path(
        dataset_dir=dataset_dir,
        state_dir=state_dir,
        seed=seed,
        starting_decision_sequence=starting_decision_sequence,
        network_allowed=network_allowed,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FounderLoop's offline golden path")
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20260722)
    parser.add_argument("--starting-decision-sequence", type=int, default=47)
    arguments = parser.parse_args()
    result = run_golden_path(
        dataset_dir=arguments.dataset_dir,
        state_dir=arguments.state_dir,
        seed=arguments.seed,
        starting_decision_sequence=arguments.starting_decision_sequence,
        network_allowed=False,
    )
    print(result.canonical_result)


if __name__ == "__main__":
    main()
