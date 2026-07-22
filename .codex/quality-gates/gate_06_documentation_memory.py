from __future__ import annotations

from common import changed_files, config, requirements, result


def matches_any(path: str, patterns: list[str]) -> bool:
    p = path.replace("\\", "/")
    return any(p.startswith(x) or p == x for x in patterns)


def run() -> dict:
    cfg = config().get("gates", {}).get("documentation_memory", {})
    req = requirements()
    files = changed_files()

    docs_required = bool(req.get("docs_required"))
    architecture_patterns = cfg.get("architecture_patterns", [])
    docs_patterns = cfg.get("acceptable_docs_patterns", [])

    architecture_changed = any(matches_any(f, architecture_patterns) for f in files)
    docs_changed = any(matches_any(f, docs_patterns) for f in files)

    if docs_required and not docs_changed:
        return result(
            "documentation_memory",
            "fail",
            "Documentation/memory update is explicitly required but no accepted "
            "documentation path changed.",
            {"changed_files": files},
        )
    if architecture_changed and not docs_changed:
        return result(
            "documentation_memory",
            "warn",
            "Architecture-relevant code changed without a durable documentation or memory update.",
            {"changed_files": files},
        )
    return result(
        "documentation_memory",
        "pass",
        "Documentation and memory gate passed.",
        {"docs_changed": docs_changed},
    )


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
