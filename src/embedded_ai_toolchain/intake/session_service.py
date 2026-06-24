from hashlib import sha256
from pathlib import Path

from embedded_ai_toolchain.contracts.baseline import BaselineCandidate
from embedded_ai_toolchain.contracts.phase0_session import Phase0SessionRecord
from embedded_ai_toolchain.contracts.project_intake import (
    BaselineGateRecord,
    Phase0Record,
    PhaseGateRecord,
)
from embedded_ai_toolchain.runtime.phase0_session_store import Phase0SessionStore


class IntakeSessionService:
    def __init__(self) -> None:
        self._store_name = ".embedded_ai_toolchain/phase0_sessions"

    def _store_for(self, project_root: Path) -> Phase0SessionStore:
        return Phase0SessionStore(project_root / self._store_name)

    def _session_id_for(self, project_name: str, project_root: Path) -> str:
        digest = sha256(f"{project_name}:{project_root.resolve()}".encode("utf-8")).hexdigest()
        return f"phase0-{digest[:16]}"

    def persist_phase0_session(
        self,
        *,
        project_name: str,
        project_root: Path,
        blocking_unknown_keys: list[str],
        phase0_complete: bool,
    ) -> Phase0SessionRecord:
        session_id = self._session_id_for(project_name, project_root)
        store = self._store_for(project_root)
        existing = store.read(session_id)
        record = Phase0SessionRecord(
            session_id=existing.session_id if existing else session_id,
            project_name=project_name,
            project_root=str(project_root),
            blocking_unknown_keys=blocking_unknown_keys,
            phase0_complete=phase0_complete,
        )
        store.write(record)
        return record

    def build_phase0_record(self, baseline_path: Path | None) -> Phase0Record:
        cold_start = baseline_path is None
        return Phase0Record(
            project_intake=PhaseGateRecord(complete=True, detail="project profile captured"),
            target_confirmation=PhaseGateRecord(complete=True, detail="target manifest confirmed"),
            constraint_confirmation=PhaseGateRecord(complete=True, detail="constraints confirmed"),
            baseline_confirmation=BaselineGateRecord(
                complete=True,
                cold_start=cold_start,
                requires_establishment=cold_start,
                baseline_path=baseline_path,
                detail="cold-start baseline required" if cold_start else "baseline confirmed",
            ),
        )

    def build_baseline_candidate(self, baseline_path: Path | None) -> BaselineCandidate:
        if baseline_path is None:
            return BaselineCandidate(status="missing", requires_establishment=True)
        return BaselineCandidate(
            status="present",
            baseline_path=baseline_path,
            requires_establishment=False,
        )
