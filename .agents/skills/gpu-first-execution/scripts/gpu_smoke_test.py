from __future__ import annotations
import json
import subprocess
import sys

def main() -> int:
    result = {"nvidia_smi": None, "torch": None}
    try:
        p = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                            "--format=csv,noheader"], capture_output=True, text=True, timeout=15)
        result["nvidia_smi"] = {"returncode": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}
    except Exception as exc:
        result["nvidia_smi"] = {"error": str(exc)}

    try:
        import torch
        cuda = bool(torch.cuda.is_available())
        payload = {
            "version": torch.__version__,
            "cuda_available": cuda,
            "cuda_runtime": torch.version.cuda,
        }
        if cuda:
            payload["device_name"] = torch.cuda.get_device_name(0)
            x = torch.randn((1024, 1024), device="cuda")
            y = x @ x.T
            torch.cuda.synchronize()
            payload["workload_device"] = str(y.device)
            payload["allocated_bytes"] = int(torch.cuda.memory_allocated())
        result["torch"] = payload
    except Exception as exc:
        result["torch"] = {"error": str(exc)}

    print(json.dumps(result, indent=2))
    ok = bool(result.get("torch", {}).get("cuda_available")) and result.get("torch", {}).get("workload_device") == "cuda:0"
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
