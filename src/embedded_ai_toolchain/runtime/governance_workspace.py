import json
import hashlib
import difflib
from pathlib import Path
from datetime import UTC, datetime

from embedded_ai_toolchain.contracts.change_contract_api import ChangeContractRequest
from embedded_ai_toolchain.contracts.generated_change import GeneratedChangeRecord
from embedded_ai_toolchain.contracts.hardware_acceptance import HardwareAcceptanceRecord
from embedded_ai_toolchain.contracts.review_artifact import ReviewArtifactRecord


class GovernanceWorkspace:
    BRIDGE_BEGIN = "<!-- embedded-ai:begin -->"
    BRIDGE_END = "<!-- embedded-ai:end -->"

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.root = project_root / ".embedded_ai"
        self.bridge_root = self.root / "bridge"
        self.context_root = self.root / "context"
        self.workflow_root = self.root / "workflow"
        self.workflow_history_root = self.workflow_root / "history"
        self.generation_history_root = self.workflow_root / "generation-history"
        self.generation_baselines_root = self.workflow_root / "generation-baselines"
        self.generated_changes_root = self.workflow_root / "generated-changes"
        self.contracts_root = self.root / "contracts"
        self.reports_root = self.root / "reports"
        self.feature_acceptance_history_root = self.reports_root / "feature_acceptance_history"
        self.variants_root = self.root / "variants"
        for path in (
            self.context_root,
            self.workflow_root,
            self.workflow_history_root,
            self.generation_history_root,
            self.generation_baselines_root,
            self.generated_changes_root,
            self.contracts_root,
            self.reports_root,
            self.feature_acceptance_history_root,
            self.variants_root,
            self.bridge_root,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def write_bridge_files(self) -> tuple[Path, Path]:
        agents_path = self.project_root / "AGENTS.md"
        claude_path = self.project_root / "CLAUDE.md"
        internal_content = (
            "# Governance Bridge\n\n"
            "Read and follow governance artifacts from:\n\n"
            "- `.embedded_ai/context/`\n"
            "- `.embedded_ai/workflow/`\n"
            "- `.embedded_ai/contracts/`\n"
            "- `.embedded_ai/reports/`\n"
        )
        internal_agents_path = self.bridge_root / "AGENTS.md"
        internal_claude_path = self.bridge_root / "CLAUDE.md"
        internal_agents_path.write_text(internal_content, encoding="utf-8")
        internal_claude_path.write_text(internal_content, encoding="utf-8")
        self._write_root_bridge(
            agents_path,
            ".embedded_ai/bridge/AGENTS.md",
        )
        self._write_root_bridge(
            claude_path,
            ".embedded_ai/bridge/CLAUDE.md",
        )
        return agents_path, claude_path

    def _write_root_bridge(self, path: Path, bridge_target: str) -> None:
        block = (
            f"{self.BRIDGE_BEGIN}\n"
            "# Embedded AI Bridge\n\n"
            f"Read and follow `{bridge_target}` before acting.\n"
            f"{self.BRIDGE_END}\n"
        )
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        if self.BRIDGE_BEGIN in existing and self.BRIDGE_END in existing:
            prefix, remainder = existing.split(self.BRIDGE_BEGIN, 1)
            _, suffix = remainder.split(self.BRIDGE_END, 1)
            merged = f"{prefix}{block}{suffix.lstrip()}"
        elif existing.strip():
            merged = f"{existing.rstrip()}\n\n{block}"
        else:
            merged = block
        path.write_text(merged, encoding="utf-8")

    def write_context(self, payload: dict[str, object]) -> Path:
        path = self.context_root / "current.json"
        enriched = {
            **payload,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        path.write_text(json.dumps(self._json_safe(enriched), indent=2), encoding="utf-8")
        return path

    def write_feature_context(self, payload: dict[str, object]) -> Path:
        path = self.context_root / "feature-current.json"
        enriched = {
            **payload,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        path.write_text(json.dumps(self._json_safe(enriched), indent=2), encoding="utf-8")
        return path

    def write_workflow_snapshot(self, snapshot_id: str, payload: dict[str, object]) -> tuple[Path, Path]:
        current_path = self.workflow_root / "current.json"
        history_path = self.workflow_history_root / f"{snapshot_id}.json"
        enriched = {
            **payload,
            "snapshot_id": snapshot_id,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        serialized = json.dumps(self._json_safe(enriched), indent=2)
        current_path.write_text(serialized, encoding="utf-8")
        history_path.write_text(serialized, encoding="utf-8")
        return current_path, history_path

    def write_generation_packet(self, batch_id: str, payload: dict[str, object]) -> tuple[Path, Path]:
        current_path = self.workflow_root / "generation-current.json"
        history_path = self.generation_history_root / f"{batch_id}.json"
        enriched = {
            **payload,
            "batch_id": batch_id,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        serialized = json.dumps(self._json_safe(enriched), indent=2)
        current_path.write_text(serialized, encoding="utf-8")
        history_path.write_text(serialized, encoding="utf-8")
        return current_path, history_path

    @staticmethod
    def _should_track_path(path: Path) -> bool:
        normalized = path.as_posix()
        return not (
            normalized.startswith(".embedded_ai/")
            or normalized.startswith("run_records/")
            or normalized.startswith("locks/")
            or normalized.startswith(".git/")
            or normalized.startswith(".pytest_cache/")
            or "/__pycache__/" in normalized
            or normalized.endswith("/__pycache__")
        )

    def _workspace_inventory(self) -> dict[str, str]:
        inventory: dict[str, str] = {}
        for file_path in sorted(path for path in self.project_root.rglob("*") if path.is_file()):
            relative = file_path.relative_to(self.project_root)
            if not self._should_track_path(relative):
                continue
            inventory[relative.as_posix()] = hashlib.sha256(file_path.read_bytes()).hexdigest()
        return inventory

    @staticmethod
    def _read_text_if_supported(file_path: Path) -> str | None:
        try:
            return file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            return None

    def write_generation_baseline(self, batch_id: str) -> Path:
        path = self.generation_baselines_root / f"{batch_id}.json"
        text_snapshots: dict[str, str] = {}
        for file_path in sorted(path for path in self.project_root.rglob("*") if path.is_file()):
            relative = file_path.relative_to(self.project_root)
            if not self._should_track_path(relative):
                continue
            text = self._read_text_if_supported(file_path)
            if text is not None:
                text_snapshots[relative.as_posix()] = text
        payload = {
            "schema_version": "1",
            "batch_id": batch_id,
            "created_at": datetime.now(UTC).isoformat(),
            "files": self._workspace_inventory(),
            "text_snapshots": text_snapshots,
        }
        path.write_text(json.dumps(self._json_safe(payload), indent=2), encoding="utf-8")
        return path

    def compute_workspace_diff(self, batch_id: str) -> list[str]:
        detail = self.compute_workspace_diff_detail(batch_id)
        return sorted(detail["added"] + detail["modified"] + detail["deleted"])

    def compute_workspace_diff_detail(self, batch_id: str) -> dict[str, list[str]]:
        path = self.generation_baselines_root / f"{batch_id}.json"
        if not path.exists():
            return {
                "added": [],
                "modified": [],
                "deleted": [],
            }
        baseline_payload = json.loads(path.read_text(encoding="utf-8"))
        baseline_files = {
            str(file_path): str(file_hash)
            for file_path, file_hash in dict(baseline_payload.get("files") or {}).items()
        }
        current_files = self._workspace_inventory()
        added = sorted(path for path in current_files if path not in baseline_files)
        deleted = sorted(path for path in baseline_files if path not in current_files)
        modified = sorted(
            path
            for path in baseline_files
            if path in current_files and baseline_files.get(path) != current_files.get(path)
        )
        return {
            "added": added,
            "modified": modified,
            "deleted": deleted,
        }

    def compute_workspace_diff_entries(self, batch_id: str) -> list[dict[str, object]]:
        path = self.generation_baselines_root / f"{batch_id}.json"
        if not path.exists():
            return []
        baseline_payload = json.loads(path.read_text(encoding="utf-8"))
        baseline_files = {
            str(file_path): str(file_hash)
            for file_path, file_hash in dict(baseline_payload.get("files") or {}).items()
        }
        current_files = self._workspace_inventory()
        entries: list[dict[str, object]] = []
        for file_path in sorted(set(baseline_files) | set(current_files)):
            before_hash = baseline_files.get(file_path)
            after_hash = current_files.get(file_path)
            if before_hash == after_hash:
                continue
            status = "modified"
            if before_hash is None:
                status = "added"
            elif after_hash is None:
                status = "deleted"
            entries.append(
                {
                    "path": file_path,
                    "status": status,
                    "before_hash": before_hash,
                    "after_hash": after_hash,
                }
            )
        return entries

    def compute_workspace_patch_hunks(self, batch_id: str) -> list[dict[str, object]]:
        path = self.generation_baselines_root / f"{batch_id}.json"
        if not path.exists():
            return []
        baseline_payload = json.loads(path.read_text(encoding="utf-8"))
        text_snapshots = {
            str(file_path): str(content)
            for file_path, content in dict(baseline_payload.get("text_snapshots") or {}).items()
        }
        patch_hunks: list[dict[str, object]] = []
        for entry in self.compute_workspace_diff_entries(batch_id):
            file_path = str(entry["path"])
            before_text = text_snapshots.get(file_path)
            current_path = self.project_root / Path(file_path)
            after_text = self._read_text_if_supported(current_path) if current_path.exists() else None
            patch_hunks.append(
                {
                    "path": file_path,
                    "status": str(entry["status"]),
                    "hunks": self._build_patch_hunks(before_text, after_text),
                }
            )
        return patch_hunks

    @staticmethod
    def _build_patch_hunks(before_text: str | None, after_text: str | None) -> list[dict[str, object]]:
        before_lines = [] if before_text is None else before_text.splitlines()
        after_lines = [] if after_text is None else after_text.splitlines()
        matcher = difflib.SequenceMatcher(a=before_lines, b=after_lines)
        hunks: list[dict[str, object]] = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            hunks.append(
                {
                    "change_type": tag,
                    "before_range": [i1 + 1, i2],
                    "after_range": [j1 + 1, j2],
                    "removed_lines": before_lines[i1:i2],
                    "added_lines": after_lines[j1:j2],
                    "context_lines": [],
                }
            )
        return hunks

    def write_generated_change_record(self, batch_id: str, payload: dict[str, object]) -> Path:
        path = self.generated_changes_root / f"{batch_id}.json"
        record = GeneratedChangeRecord(
            **{
                **payload,
                "batch_id": batch_id,
                "created_at": datetime.now(UTC).isoformat(),
                "artifact_path": str(path),
            }
        )
        path.write_text(json.dumps(self._json_safe(record), indent=2), encoding="utf-8")
        return path

    def write_change_contract(self, request: ChangeContractRequest) -> Path:
        path = self.contracts_root / f"{request.batch_id}.json"
        path.write_text(json.dumps(self._json_safe(request.model_dump()), indent=2), encoding="utf-8")
        return path

    def write_report(self, report_id: str, payload: dict[str, object]) -> Path:
        path = self.reports_root / f"{report_id}.json"
        path.write_text(json.dumps(self._json_safe(payload), indent=2), encoding="utf-8")
        return path

    def write_hardware_acceptance(self, payload: dict[str, object]) -> Path:
        path = self.reports_root / "hardware_acceptance_matrix.json"
        record = HardwareAcceptanceRecord(**payload)
        path.write_text(json.dumps(self._json_safe(record), indent=2), encoding="utf-8")
        return path

    def write_feature_acceptance(self, payload: dict[str, object]) -> tuple[Path, Path]:
        current_path = self.reports_root / "feature_acceptance_current.json"
        history_path = self.feature_acceptance_history_root / f"{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}.json"
        serialized = json.dumps(self._json_safe(payload), indent=2)
        current_path.write_text(serialized, encoding="utf-8")
        history_path.write_text(serialized, encoding="utf-8")
        return current_path, history_path

    def write_review_artifact(self, artifact_id: str, payload: dict[str, object]) -> Path:
        path = self.contracts_root / f"{artifact_id}.json"
        record = ReviewArtifactRecord(**payload)
        path.write_text(json.dumps(self._json_safe(record), indent=2), encoding="utf-8")
        return path

    def _json_safe(self, value: object) -> object:
        if isinstance(value, Path):
            return str(value)
        if hasattr(value, "model_dump"):
            return self._json_safe(value.model_dump())
        if isinstance(value, dict):
            return {key: self._json_safe(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._json_safe(item) for item in value]
        return value
