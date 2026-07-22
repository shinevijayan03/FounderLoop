from __future__ import annotations

from common import config, requirements, result, run_command


def run() -> dict:
    cfg = config().get("gates", {}).get("performance_gpu", {})
    req = requirements()
    gpu_required = bool(req.get("gpu_required"))
    perf_required = bool(req.get("performance_required"))
    commands = list(cfg.get("commands", []))
    outputs = []

    if gpu_required:
        smoke = cfg.get("gpu_smoke_command")
        if not smoke:
            return result(
                "performance_gpu", "fail", "GPU is required but no GPU smoke command is configured."
            )
        gpu_run = run_command(smoke, timeout=300)
        outputs.append(gpu_run)
        if gpu_run["returncode"] != 0:
            return result(
                "performance_gpu",
                "fail",
                "GPU requirement is active and the GPU smoke test failed.",
                {"runs": outputs},
            )

    if perf_required:
        if not commands:
            return result(
                "performance_gpu",
                "fail",
                "Performance verification is required but no benchmark/profile "
                "command is configured.",
            )
        for cmd in commands:
            outputs.append(run_command(cmd, timeout=1800))
        failed = [o for o in outputs if o["returncode"] != 0]
        if failed:
            return result(
                "performance_gpu",
                "fail",
                "Required performance/GPU verification failed.",
                {"runs": outputs},
            )

    if gpu_required or perf_required:
        return result(
            "performance_gpu",
            "pass",
            "Required performance/GPU verification passed.",
            {"runs": outputs},
        )
    return result(
        "performance_gpu", "pass", "No hard GPU or performance requirement is active for this task."
    )


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
