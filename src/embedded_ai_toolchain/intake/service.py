from dataclasses import dataclass
from pathlib import Path

from embedded_ai_toolchain.domain.enums import UnknownSeverity
from embedded_ai_toolchain.domain.models import ProjectProfile, TargetManifest, UnknownItem


@dataclass(slots=True)
class UnknownEvaluation:
    can_proceed: bool
    blocking_keys: list[str]


@dataclass(slots=True)
class IntakeContext:
    project_profile: ProjectProfile
    target_manifest: TargetManifest
    cold_start: bool
    baseline_path: Path | None


class IntakeService:
    def evaluate_unknowns(
        self,
        unknowns: list[UnknownItem],
        conflict_keys: list[str] | None = None,
    ) -> UnknownEvaluation:
        blocking = [item.key for item in unknowns if item.severity == UnknownSeverity.BLOCKING]
        blocking.extend(conflict_keys or [])
        return UnknownEvaluation(can_proceed=not blocking, blocking_keys=blocking)

    def build_context(
        self,
        project_profile: ProjectProfile,
        target_manifest: TargetManifest,
        unknowns: list[UnknownItem],
        baseline_path: Path | None,
        conflict_keys: list[str] | None = None,
    ) -> IntakeContext:
        evaluation = self.evaluate_unknowns(unknowns, conflict_keys=conflict_keys)
        if not evaluation.can_proceed:
            raise ValueError(f"blocking unknowns: {evaluation.blocking_keys}")

        return IntakeContext(
            project_profile=project_profile,
            target_manifest=target_manifest,
            cold_start=baseline_path is None,
            baseline_path=baseline_path,
        )
