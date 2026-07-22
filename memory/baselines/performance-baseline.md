# Performance Baseline

## Windows reference profile — 2026-07-22

- Command: `.venv\Scripts\python.exe scripts/benchmark_reference.py`
- Profile: Windows 11, Python 3.12.7, 8 logical CPUs; in-process FastAPI TestClient; `perf_counter`; warm-up excluded; RSS sampled every 10 ms.
- 1,000 signal POSTs: p50 48.080 ms, p95 64.458 ms, 0% errors (target p95 <750 ms, errors <1%).
- 100 page reads over a 10,000-row database, page size 200: p50 26.338 ms, p95 40.557 ms (target p95 <500 ms).
- 890-record golden path: 16.083 seconds, 136,904,704-byte peak process RSS, ledger verified, zero external mutations (targets <120 seconds and <1 GB).
- Timing includes instrumentation and local SQLite I/O. Results are a fixed-machine reference, not a production capacity claim.
