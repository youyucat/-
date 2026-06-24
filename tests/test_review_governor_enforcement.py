from pathlib import Path
import json

from embedded_ai_toolchain.adapters.mock import MockAdapterBundle
from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter


def test_executor_stops_before_build_when_review_returns_must_fix(tmp_path: Path) -> None:
    executor = LoopExecutor(
        MockAdapterBundle(success=True),
        run_record_writer=RunRecordWriter(tmp_path / "records"),
    )
    executor.review_service.review = lambda: {
        "attempted": True,
        "passed": False,
        "risk_level": "high",
        "must_fix": ["interrupt vector mismatch"],
        "rule_hits": ["safety.review.block_flash"],
    }

    result = executor.run()
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert result.final_state == "blocked"
    assert result.next_action == "resolve_review_findings"
    assert payload["review"]["must_fix"] == ["interrupt vector mismatch"]


def test_executor_stops_before_build_when_governor_detects_violation(tmp_path: Path) -> None:
    executor = LoopExecutor(
        MockAdapterBundle(success=True),
        run_record_writer=RunRecordWriter(tmp_path / "records"),
    )
    executor.governor_service.govern = lambda **_: {
        "attempted": True,
        "passed": False,
        "self_approval_detected": True,
        "evidence_hidden": False,
        "out_of_order_transition": False,
        "blocking_reason": "self approval detected",
        "violations": ["no_self_approval"],
    }

    result = executor.run()
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert result.final_state == "blocked"
    assert result.next_action == "resolve_governor_violation"
    assert payload["governor"]["blocking_reason"] == "self approval detected"
