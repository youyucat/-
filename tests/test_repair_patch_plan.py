from embedded_ai_toolchain.agent_api.repair_api import run_repair
from embedded_ai_toolchain.contracts.patch_plan import PatchPlan
from embedded_ai_toolchain.contracts.repair import RepairRequest
from embedded_ai_toolchain.diagnosis.service import DiagnosisResult
from embedded_ai_toolchain.repair.service import RepairDecision, RepairService


def test_run_repair_returns_patch_plan_metadata() -> None:
    result = run_repair(
        RepairRequest(
            diagnosis_category="verification",
            diagnosis_summary="tcp timeout after boot",
            diagnosis_source_detail="tcp timeout",
            repair_cycle_count=0,
            max_repair_cycles=1,
            allowed_scope=["verify_config"],
            acceptance_contract={
                "type": "serial_pattern",
                "expect": "GAME:READY",
            },
            evidence_patch_hunks=[
                {
                    "path": "App/uart_cmd.c",
                    "status": "modified",
                    "hunks": [{"removed_lines": ["old"], "added_lines": ["new"], "context_lines": []}],
                }
            ],
        )
    )

    assert result.patch_plan.allowed_scope == ["verify_config"]
    assert result.patch_plan.risk_level in {"low", "medium", "high"}
    assert result.patch_plan.acceptance_contract == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }
    assert result.patch_plan.evidence_bindings[0]["path"] == "App/uart_cmd.c"
    assert result.patch_plan.evidence_bindings[0]["hunk_count"] == 1


def test_repair_service_returns_typed_result_with_patch_plan() -> None:
    result = RepairService().repair(
        DiagnosisResult(
            ok=True,
            summary="tcp verification timeout",
            category="verification",
            source_detail="tcp timeout",
            pipeline_stage="verify",
            technical_category="tcp_verification",
            auto_repair_allowed=True,
            acceptance_contract={
                "type": "serial_pattern",
                "expect": "GAME:READY",
            },
            evidence_patch_hunks=[
                {
                    "path": "App/uart_cmd.c",
                    "status": "modified",
                    "hunks": [{"removed_lines": ["old"], "added_lines": ["new"], "context_lines": []}],
                }
            ],
        ),
        RepairDecision(
            allowed=True,
            allowed_scope=["verify_config"],
            reason="repair allowed for verification",
            budget_exhausted=False,
        ),
    )

    assert result.ok is True
    assert isinstance(result.patch_plan, PatchPlan)
    assert result.patch_plan.allowed_scope == ["verify_config"]
    assert result.patch_plan.acceptance_contract == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }
    assert result.patch_plan.evidence_bindings == [
        {
            "path": "App/uart_cmd.c",
            "status": "modified",
            "hunk_count": 1,
        }
    ]
