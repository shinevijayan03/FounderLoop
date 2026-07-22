from __future__ import annotations

from common import changed_files, config, result


def run() -> dict:
    cfg = config().get("gates", {}).get("scope_diff", {})
    files = changed_files()
    forbidden = []
    for f in files:
        normalized = f.replace("\\", "/")
        for bad in cfg.get("forbidden_paths", []):
            if normalized == bad or normalized.endswith("/" + bad):
                forbidden.append(f)
    if forbidden:
        return result(
            "scope_diff",
            "fail",
            "Forbidden sensitive paths are present in the working diff.",
            {"files": forbidden},
        )

    limit = int(cfg.get("max_changed_files", 150))
    if len(files) > limit:
        return result(
            "scope_diff",
            "warn",
            f"Large diff: {len(files)} changed/untracked files exceeds advisory limit {limit}.",
            {"count": len(files)},
        )

    return result(
        "scope_diff",
        "pass",
        f"Diff hygiene passed for {len(files)} changed/untracked files.",
        {"count": len(files), "files": files[:200]},
    )


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
