from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_records_recovery_action_when_repair_is_blocked(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=False,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["recovery"]["action"]
    assert payload["recovery"]["detail"]
