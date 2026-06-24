from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.agent_api.oracle_api import run_oracle
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.contracts.oracle import OracleRequest


def test_run_oracle_requires_reconfirmation_when_oracle_version_changes() -> None:
    result = run_oracle(
        OracleRequest(
            require_approval=True,
            changed=True,
        )
    )

    assert result.may_update is True
    assert result.requires_baseline_reconfirmation is True
    assert result.next_action == "reconfirm_baseline"
    assert result.oracle_governance.model_dump() == {
        "changed": True,
        "requires_approval": True,
        "requires_baseline_reconfirmation": True,
    }


def test_run_loop_stops_for_baseline_reconfirmation_when_oracle_changed(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            oracle_changed=True,
            oracle_require_approval=True,
        )
    )

    assert result.final_state == "pending_baseline"
    assert result.next_action == "reconfirm_baseline"
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["oracle_governance"] == {
        "changed": True,
        "requires_approval": True,
        "requires_baseline_reconfirmation": True,
    }
