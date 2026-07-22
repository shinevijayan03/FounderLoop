"""Fixed-profile FounderLoop release benchmark with warm-up excluded."""

from __future__ import annotations

import copy
import json
import os
import platform
import statistics
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import psutil
from fastapi.testclient import TestClient

from apps.api.main import create_app
from founderloop.adapters.sqlite.signal_repository import SQLiteSignalRepository
from founderloop.demo import run_golden_path
from founderloop.domain.models import ProductSignal

ROOT = Path(__file__).resolve().parents[1]
ORG_ID = "3f654879-23a8-49f1-889f-f198438e393a"


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(fraction * len(ordered)) - 1))
    return ordered[index]


def signal_payload(template: dict[str, Any], sequence: int) -> dict[str, Any]:
    payload = copy.deepcopy(template)
    payload["signal_id"] = f"70000000-0000-7000-8000-{sequence:012x}"
    payload["source_event_id"] = f"benchmark:telemetry:{sequence:05d}"
    payload["session_id"] = f"ses_benchmark_{sequence:05d}"
    payload["user_ref"] = f"usr_benchmark_{sequence:05d}"
    return payload


def sample_peak_rss(action: Callable[[], Any]) -> tuple[Any, int]:
    process = psutil.Process()
    samples: list[int] = [process.memory_info().rss]
    stopped = threading.Event()

    def sample() -> None:
        while not stopped.wait(0.01):
            samples.append(process.memory_info().rss)

    sampler = threading.Thread(target=sample, daemon=True)
    sampler.start()
    try:
        return action(), max(samples)
    finally:
        stopped.set()
        sampler.join(timeout=1)
        samples.append(process.memory_info().rss)


def main() -> int:
    template_document = json.loads(
        (ROOT / "datasets/demo_ai_assistant/telemetry_events.json").read_text(encoding="utf-8")
    )
    template = template_document["records"][0]

    with tempfile.TemporaryDirectory(prefix="founderloop-benchmark-") as temp:
        state = Path(temp)
        os.environ["FOUNDERLOOP_DATABASE_PATH"] = str(state / "api.sqlite3")
        os.environ["FOUNDERLOOP_LEDGER_PATH"] = str(state / "DECISIONS.md")
        os.environ["FOUNDERLOOP_DEVELOPMENT_ORG_ID"] = ORG_ID
        os.environ["FOUNDERLOOP_DEVELOPMENT_ROLE"] = "operator"
        os.environ["FOUNDERLOOP_PROVIDER_MODE"] = "deterministic"
        os.environ["FOUNDERLOOP_DISABLE_NETWORK"] = "1"

        request_durations_ms: list[float] = []
        errors = 0
        with TestClient(create_app()) as client:
            for sequence in range(1, 21):
                response = client.post(
                    "/api/v1/signals",
                    json=signal_payload(template, sequence),
                    headers={"Idempotency-Key": f"warmup-{sequence:08d}"},
                )
                if response.status_code != 201:
                    raise RuntimeError(f"warm-up request failed: {response.status_code}")

            for sequence in range(21, 1021):
                started_ns = time.perf_counter_ns()
                response = client.post(
                    "/api/v1/signals",
                    json=signal_payload(template, sequence),
                    headers={"Idempotency-Key": f"measure-{sequence:08d}"},
                )
                request_durations_ms.append((time.perf_counter_ns() - started_ns) / 1_000_000)
                if response.status_code != 201:
                    errors += 1

            repository = SQLiteSignalRepository(state / "api.sqlite3")
            for sequence in range(1021, 10001):
                repository.add(ProductSignal.model_validate(signal_payload(template, sequence)))

            read_durations_ms: list[float] = []
            for _ in range(5):
                if client.get("/api/v1/signals?limit=200").status_code != 200:
                    raise RuntimeError("read warm-up failed")
            for _ in range(100):
                started_ns = time.perf_counter_ns()
                response = client.get("/api/v1/signals?limit=200")
                read_durations_ms.append((time.perf_counter_ns() - started_ns) / 1_000_000)
                if response.status_code != 200 or response.json()["total"] != 10000:
                    raise RuntimeError("paginated read benchmark returned an invalid result")

        golden_state = state / "golden"
        golden_started = time.perf_counter()
        golden_result, peak_rss = sample_peak_rss(
            lambda: run_golden_path(
                dataset_dir=ROOT / "datasets/demo_ai_assistant",
                state_dir=golden_state,
            )
        )
        golden_seconds = time.perf_counter() - golden_started
        write_p50_ms = round(statistics.median(request_durations_ms), 3)
        write_p95_ms = round(percentile(request_durations_ms, 0.95), 3)
        error_rate = errors / len(request_durations_ms)
        read_p50_ms = round(statistics.median(read_durations_ms), 3)
        read_p95_ms = round(percentile(read_durations_ms, 0.95), 3)

        report = {
            "profile": {
                "platform": platform.platform(),
                "python": sys.version.split()[0],
                "logical_cpu_count": os.cpu_count(),
                "timing": "perf_counter wall time; 20 write and 5 read warm-ups excluded",
                "measurement_overhead": "in-process FastAPI TestClient; RSS sampled at 10ms",
            },
            "single_signal_requests": {
                "sample_count": len(request_durations_ms),
                "p50_ms": write_p50_ms,
                "p95_ms": write_p95_ms,
                "error_rate": error_rate,
                "threshold": "p95 < 750ms and errors < 1%",
            },
            "paginated_reads_at_10000_rows": {
                "sample_count": len(read_durations_ms),
                "page_size": 200,
                "p50_ms": read_p50_ms,
                "p95_ms": read_p95_ms,
                "threshold": "p95 < 500ms",
            },
            "golden_path": {
                "input_records": 890,
                "runtime_seconds": round(golden_seconds, 3),
                "peak_process_rss_bytes": peak_rss,
                "ledger_verified": golden_result.ledger_chain_verified,
                "external_mutations": len(golden_result.external_mutations),
                "threshold": "runtime < 120s and peak RSS < 1GB",
            },
        }
        print(json.dumps(report, indent=2, sort_keys=True))
        passed = (
            write_p95_ms < 750
            and error_rate < 0.01
            and read_p95_ms < 500
            and golden_seconds < 120
            and peak_rss < 1_000_000_000
            and golden_result.ledger_chain_verified
            and not golden_result.external_mutations
        )
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
