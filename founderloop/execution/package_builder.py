"""Build traceable local execution packages without external side effects."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, cast
from uuid import NAMESPACE_URL, UUID, uuid5

from founderloop.domain.errors import UnsafeArtifactPathError
from founderloop.domain.models import ExecutionArtifact, ExecutionManifest

_SAFE_FILENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
_DECISION_ID = re.compile(r"^DEC-[0-9]{6}$")
_RESERVED_WINDOWS_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{number}" for number in range(1, 10)),
    *(f"LPT{number}" for number in range(1, 10)),
}
_SUPPORTED_KINDS = {"prd", "acceptance_criteria", "issue_draft", "rollout"}


def _unsafe(filename: object, reason: str) -> UnsafeArtifactPathError:
    return UnsafeArtifactPathError(f"unsafe artifact filename {filename!r}: {reason}")


def _as_jsonable(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        payload = dict(value)
    else:
        dump = getattr(value, "model_dump", None)
        if dump is None:
            raise TypeError("decision must be a mapping or expose model_dump()")
        payload = dump(mode="json")
    return cast(dict[str, Any], json.loads(json.dumps(payload, default=str)))


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _validate_filename(filename: object) -> str:
    if not isinstance(filename, str) or not filename:
        raise _unsafe(filename, "filename must be a non-empty string")
    if unicodedata.normalize("NFKC", filename) != filename or not filename.isascii():
        raise _unsafe(filename, "Unicode-normalized ASCII filenames are required")
    if PurePosixPath(filename).is_absolute() or PureWindowsPath(filename).is_absolute():
        raise _unsafe(filename, "absolute paths are forbidden")
    if "/" in filename or "\\" in filename or filename in {".", ".."}:
        raise _unsafe(filename, "path components are forbidden")
    if filename.endswith((" ", ".")) or not _SAFE_FILENAME.fullmatch(filename):
        raise _unsafe(filename, "filename contains forbidden characters")
    if filename.split(".", 1)[0].upper() in _RESERVED_WINDOWS_NAMES:
        raise _unsafe(filename, "Windows reserved names are forbidden")
    return filename


class BuildExecutionPackage:
    """Render approved decision materials beneath an application-controlled root."""

    def __init__(self, *, package_root: str | Path) -> None:
        self.package_root = Path(package_root)

    def build(
        self,
        *,
        decision: Any,
        requested_artifacts: Sequence[Mapping[str, Any]],
    ) -> ExecutionManifest:
        """Validate every path first, then atomically publish a local package."""

        requests = self._validate_requests(requested_artifacts)
        decision_payload = _as_jsonable(decision)
        decision_id = str(decision_payload.get("decision_id", ""))
        if not _DECISION_ID.fullmatch(decision_id):
            raise ValueError("execution packages require a persisted DEC-000000 decision ID")

        identity = _canonical_json(
            {
                "decision_id": decision_id,
                "requested_artifacts": requests,
            }
        )
        package_id = uuid5(NAMESPACE_URL, f"founderloop:execution:{identity}")
        final_directory = self.package_root / str(package_id)
        root = self.package_root.resolve()
        if not final_directory.resolve().is_relative_to(root):
            raise UnsafeArtifactPathError("resolved package path escaped the configured root")
        if final_directory.exists():
            if final_directory.is_symlink():
                raise UnsafeArtifactPathError("symbolic-link package directories are forbidden")
            return self._load_verified_package(final_directory, package_id, decision_id, requests)

        self.package_root.mkdir(parents=True, exist_ok=True)
        staging_directory = Path(
            tempfile.mkdtemp(prefix=f".{package_id}.", suffix=".tmp", dir=self.package_root)
        )
        published = False
        try:
            artifacts: list[ExecutionArtifact] = []
            for request in requests:
                filename = request["filename"]
                kind = request["kind"]
                artifact_path = staging_directory / filename
                content = self._render_artifact(kind, decision_payload)
                self._write_fsynced(artifact_path, content.encode("utf-8"))
                artifacts.append(
                    ExecutionArtifact(
                        kind=kind,
                        path=final_directory / filename,
                        checksum_sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                    )
                )

            manifest_path = final_directory / "MANIFEST.json"
            manifest = ExecutionManifest(
                package_id=package_id,
                decision_id=decision_id,
                artifacts=artifacts,
                manifest_path=manifest_path,
            )
            manifest_bytes = (
                json.dumps(manifest.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
            ).encode("utf-8")
            self._write_fsynced(staging_directory / "MANIFEST.json", manifest_bytes)
            os.replace(staging_directory, final_directory)
            published = True
            return manifest
        finally:
            if not published and staging_directory.exists():
                shutil.rmtree(staging_directory)

    def _validate_requests(
        self, requested_artifacts: Sequence[Mapping[str, Any]]
    ) -> list[dict[str, str]]:
        if not requested_artifacts:
            raise ValueError("at least one execution artifact is required")
        validated: list[dict[str, str]] = []
        seen_names: set[str] = set()
        for request in requested_artifacts:
            if set(request) != {"kind", "filename"}:
                raise ValueError("artifact requests require only kind and filename")
            filename = _validate_filename(request["filename"])
            folded = filename.casefold()
            if folded == "manifest.json" or folded in seen_names:
                raise _unsafe(filename, "duplicate or manifest-reserved filename")
            seen_names.add(folded)
            kind = str(request["kind"])
            if kind not in _SUPPORTED_KINDS:
                raise ValueError(f"unsupported execution artifact kind: {kind}")
            validated.append({"kind": kind, "filename": filename})
        return validated

    def _render_artifact(self, kind: str, decision: Mapping[str, Any]) -> str:
        decision_id = str(decision["decision_id"])
        rationale = str(decision.get("rationale", "No rationale supplied."))
        selected_variant = str(decision.get("selected_variant", ""))
        verdict = str(decision.get("verdict", ""))
        evidence = decision.get("evidence_references", [])
        if kind == "prd":
            return (
                f"# Product Requirements for {decision_id}\n\n"
                f"Decision: **{verdict}** variant **{selected_variant}**.\n\n"
                f"## Rationale\n\n{rationale}\n\n"
                f"## Evidence references\n\n{_canonical_json(evidence)}\n"
            )
        if kind == "acceptance_criteria":
            return (
                f"# Acceptance Criteria for {decision_id}\n\n"
                "- [ ] The implementation remains traceable to this decision.\n"
                "- [ ] Guardrails and the fallback variant are verified.\n"
                "- [ ] Rollout telemetry is reviewed before expansion.\n"
            )
        if kind == "issue_draft":
            return (
                f"# Local Issue Draft for {decision_id}\n\n"
                f"Implement the approved **{verdict}** plan for variant **{selected_variant}**.\n\n"
                "This file is a draft only; package creation performs no external mutation.\n"
            )
        rollout = {
            "decision_id": decision_id,
            "rollout_percentage": decision.get("rollout_percentage", 0),
            "approval_required": decision.get("approval_required", True),
            "fallback_variant": decision.get("fallback_variant"),
            "kill_condition": decision.get("kill_condition"),
        }
        return json.dumps(rollout, indent=2, sort_keys=True, default=str) + "\n"

    def _load_verified_package(
        self,
        directory: Path,
        package_id: UUID,
        decision_id: str,
        requests: Sequence[Mapping[str, str]],
    ) -> ExecutionManifest:
        manifest_path = directory / "MANIFEST.json"
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = ExecutionManifest.model_validate(payload)
        except (OSError, ValueError) as exc:
            raise RuntimeError("existing execution package manifest is invalid") from exc
        if manifest.package_id != package_id or manifest.decision_id != decision_id:
            raise RuntimeError("existing execution package identity mismatch")
        if Path(manifest.manifest_path).resolve() != manifest_path.resolve():
            raise RuntimeError("existing execution package manifest path mismatch")
        expected_artifacts = {(request["kind"], request["filename"]) for request in requests}
        actual_artifacts = {
            (artifact.kind, Path(artifact.path).name) for artifact in manifest.artifacts
        }
        if actual_artifacts != expected_artifacts:
            raise RuntimeError("existing execution package artifact set mismatch")
        for artifact in manifest.artifacts:
            artifact_path = Path(artifact.path).resolve()
            if (
                Path(artifact.path).is_symlink()
                or not artifact_path.is_relative_to(directory.resolve())
                or not artifact_path.is_file()
            ):
                raise RuntimeError("existing execution package artifact is missing or unsafe")
            checksum = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
            if checksum != artifact.checksum_sha256:
                raise RuntimeError("existing execution package artifact checksum mismatch")
        return manifest

    @staticmethod
    def _write_fsynced(path: Path, content: bytes) -> None:
        with path.open("wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
