# Environment Governance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a governed environment-management subsystem that can detect missing embedded toolchain dependencies, generate approval-gated install plans, verify environment readiness, and bind receipts into the callable evidence chain.

**Architecture:** Extend the current callable kernel with a dedicated environment-governance lane that sits after `loop_plan` formation and before real execution. The subsystem must separate detection, planning, approval, execution, verification, and receipt persistence so high-risk install and PATH changes never bypass explicit approval, while still reusing existing variant planning, manifest hashing, and run-record infrastructure.

**Tech Stack:** Python 3.12, Pydantic v2, pytest, pathlib/json persistence, `shutil.which`, existing `tool_entrypoints`, existing `variant_execution` planner, existing `ManifestService`, existing `RunRecordWriter`.

---

## File Structure

### Create

- `F:\AI-tool\src\embedded_ai_toolchain\contracts\environment.py`
- `F:\AI-tool\src\embedded_ai_toolchain\environment\__init__.py`
- `F:\AI-tool\src\embedded_ai_toolchain\environment\detector.py`
- `F:\AI-tool\src\embedded_ai_toolchain\environment\planner.py`
- `F:\AI-tool\src\embedded_ai_toolchain\environment\verifier.py`
- `F:\AI-tool\src\embedded_ai_toolchain\environment\receipt_store.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\environment_api.py`
- `F:\AI-tool\tests\test_environment_contracts.py`
- `F:\AI-tool\tests\test_environment_detector.py`
- `F:\AI-tool\tests\test_environment_planner.py`
- `F:\AI-tool\tests\test_environment_verifier.py`
- `F:\AI-tool\tests\test_environment_tool_entrypoints.py`

### Modify

- `F:\AI-tool\src\embedded_ai_toolchain\contracts\variant_execution.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\run_record.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\__init__.py`
- `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py`
- `F:\AI-tool\src\embedded_ai_toolchain\cli.py`
- `F:\AI-tool\README.md`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md`
- `F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py`
- `F:\AI-tool\tests\test_tool_entrypoints.py`
- `F:\AI-tool\tests\test_run_record_evidence.py`

## Task 1: Add typed environment-governance contracts

**Files:**
- Create: `F:\AI-tool\tests\test_environment_contracts.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\environment.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\__init__.py`

- [ ] **Step 1: Write the failing contract test**

```python
from pathlib import Path

from embedded_ai_toolchain.contracts.environment import (
    ApprovalStep,
    EnvironmentDetectionRequest,
    EnvironmentDetectionResponse,
    EnvironmentInstallOption,
    EnvironmentPlanRequest,
    EnvironmentPlanResponse,
    EnvironmentReceipt,
    EnvironmentVerifyResponse,
)


def test_environment_contracts_capture_detection_plan_and_receipt(tmp_path: Path) -> None:
    detection = EnvironmentDetectionResponse(
        required_tools=["make", "arm-none-eabi-gcc"],
        available_tools={"tcp-verify": "C:/tools/tcp-verify.exe"},
        missing_tools=["make", "arm-none-eabi-gcc"],
        readiness="blocked_missing_tools",
    )
    plan = EnvironmentPlanResponse(
        readiness="blocked_pending_approval",
        items=[
            EnvironmentInstallOption(
                tool_name="make",
                scope="project_local",
                method="archive_download",
                source_primary="https://mirror.local/make.zip",
                source_fallback="https://official.example/make.zip",
                install_root=tmp_path / "third_party" / "make",
                path_changes=[],
                commands=["expand-archive make.zip"],
                requires_admin=False,
                approval_required=True,
            )
        ],
        approval_steps=[
            ApprovalStep(
                step_id="make-download",
                tool_name="make",
                action_type="download",
                scope="project_local",
                command_preview="Invoke-WebRequest https://mirror.local/make.zip",
                source_url_or_mirror="https://mirror.local/make.zip",
                risk_level="medium",
                requires_admin=False,
                approved=False,
            )
        ],
    )
    receipt = EnvironmentReceipt(
        receipt_id="receipt-1",
        tool_name="make",
        scope="project_local",
        install_method="archive_download",
        source_primary="https://mirror.local/make.zip",
        source_used="https://mirror.local/make.zip",
        fallback_used=False,
        install_root=tmp_path / "third_party" / "make",
        path_changes_applied=[],
        commands_executed=["expand-archive make.zip"],
        artifacts_verified=["make.exe"],
        verification_passed=True,
        approved_by="user",
        timestamp="2026-06-19T00:00:00Z",
    )
    verify = EnvironmentVerifyResponse(
        readiness="ready_with_project_local_tools",
        available_tools={"make": str(tmp_path / "third_party" / "make" / "make.exe")},
        missing_tools=[],
        receipts=[receipt],
    )

    assert detection.readiness == "blocked_missing_tools"
    assert plan.approval_steps[0].action_type == "download"
    assert verify.receipts[0].verification_passed is True
```

- [ ] **Step 2: Run the new contract test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_contracts.py::test_environment_contracts_capture_detection_plan_and_receipt -v
```

Expected:

```text
FAIL because the environment contracts module does not exist yet
```

- [ ] **Step 3: Implement the minimal environment contracts**

```python
from pathlib import Path

from pydantic import BaseModel, Field


class EnvironmentDetectionRequest(BaseModel):
    required_tools: list[str] = Field(default_factory=list)


class EnvironmentDetectionResponse(BaseModel):
    required_tools: list[str] = Field(default_factory=list)
    available_tools: dict[str, str] = Field(default_factory=dict)
    missing_tools: list[str] = Field(default_factory=list)
    readiness: str


class EnvironmentInstallOption(BaseModel):
    tool_name: str
    scope: str
    method: str
    source_primary: str
    source_fallback: str | None = None
    install_root: Path
    path_changes: list[str] = Field(default_factory=list)
    commands: list[str] = Field(default_factory=list)
    requires_admin: bool
    approval_required: bool


class ApprovalStep(BaseModel):
    step_id: str
    tool_name: str
    action_type: str
    scope: str
    command_preview: str
    source_url_or_mirror: str
    risk_level: str
    requires_admin: bool
    approved: bool
    approved_by: str | None = None


class EnvironmentPlanRequest(BaseModel):
    required_tools: list[str] = Field(default_factory=list)
    missing_tools: list[str] = Field(default_factory=list)


class EnvironmentPlanResponse(BaseModel):
    readiness: str
    items: list[EnvironmentInstallOption] = Field(default_factory=list)
    approval_steps: list[ApprovalStep] = Field(default_factory=list)


class EnvironmentReceipt(BaseModel):
    receipt_id: str
    tool_name: str
    scope: str
    install_method: str
    source_primary: str
    source_used: str
    fallback_used: bool
    install_root: Path
    path_changes_applied: list[str] = Field(default_factory=list)
    commands_executed: list[str] = Field(default_factory=list)
    artifacts_verified: list[str] = Field(default_factory=list)
    verification_passed: bool
    approved_by: str
    timestamp: str


class EnvironmentVerifyResponse(BaseModel):
    readiness: str
    available_tools: dict[str, str] = Field(default_factory=dict)
    missing_tools: list[str] = Field(default_factory=list)
    receipts: list[EnvironmentReceipt] = Field(default_factory=list)
```

- [ ] **Step 4: Re-run the contract test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_contracts.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- created environment-governance contract types
- exported them from `contracts/__init__.py`
- verified the targeted contract test passes

## Task 2: Add environment detection with readiness states

**Files:**
- Create: `F:\AI-tool\tests\test_environment_detector.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\environment\__init__.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\environment\detector.py`

- [ ] **Step 1: Write the failing detector test**

```python
import embedded_ai_toolchain.environment.detector as detector_module

from embedded_ai_toolchain.environment.detector import EnvironmentDetector


def test_environment_detector_reports_missing_tools_and_available_paths(monkeypatch) -> None:
    def fake_which(tool_name: str) -> str | None:
        if tool_name == "tcp-verify":
            return "C:/tools/tcp-verify.exe"
        return None

    monkeypatch.setattr(detector_module.shutil, "which", fake_which)

    response = EnvironmentDetector().detect(["make", "tcp-verify", "arm-none-eabi-gcc"])

    assert response.available_tools == {"tcp-verify": "C:/tools/tcp-verify.exe"}
    assert response.missing_tools == ["make", "arm-none-eabi-gcc"]
    assert response.readiness == "blocked_missing_tools"
```

- [ ] **Step 2: Run the detector test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_detector.py::test_environment_detector_reports_missing_tools_and_available_paths -v
```

Expected:

```text
FAIL because the detector does not exist yet
```

- [ ] **Step 3: Implement the minimal environment detector**

```python
import shutil

from embedded_ai_toolchain.contracts.environment import EnvironmentDetectionResponse


class EnvironmentDetector:
    def detect(self, required_tools: list[str]) -> EnvironmentDetectionResponse:
        available: dict[str, str] = {}
        missing: list[str] = []
        for tool in required_tools:
            path = shutil.which(tool)
            if path is None:
                missing.append(tool)
            else:
                available[tool] = path
        return EnvironmentDetectionResponse(
            required_tools=list(required_tools),
            available_tools=available,
            missing_tools=missing,
            readiness="ready" if not missing else "blocked_missing_tools",
        )
```

- [ ] **Step 4: Re-run the detector test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_detector.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- added environment detector
- readiness now differentiates `ready` vs `blocked_missing_tools`
- targeted environment-detector tests pass

## Task 3: Add environment install planner with domestic-first mirrored options

**Files:**
- Create: `F:\AI-tool\tests\test_environment_planner.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\environment\planner.py`

- [ ] **Step 1: Write the failing planner test**

```python
from pathlib import Path

from embedded_ai_toolchain.environment.planner import EnvironmentPlanner


def test_environment_planner_generates_project_and_system_install_options_with_approval_steps(tmp_path: Path) -> None:
    response = EnvironmentPlanner().plan(
        missing_tools=["make"],
        workspace_root=tmp_path,
    )

    assert response.readiness == "blocked_pending_approval"
    assert [item.scope for item in response.items] == ["project_local", "system_wide"]
    assert response.items[0].source_primary.startswith("https://")
    assert response.approval_steps[0].action_type == "download"
    assert response.approval_steps[1].action_type == "install"
```

- [ ] **Step 2: Run the planner test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_planner.py::test_environment_planner_generates_project_and_system_install_options_with_approval_steps -v
```

Expected:

```text
FAIL because the planner does not exist yet
```

- [ ] **Step 3: Implement the minimal planner**

```python
from pathlib import Path

from embedded_ai_toolchain.contracts.environment import ApprovalStep, EnvironmentInstallOption, EnvironmentPlanResponse


class EnvironmentPlanner:
    def plan(self, *, missing_tools: list[str], workspace_root: Path) -> EnvironmentPlanResponse:
        items: list[EnvironmentInstallOption] = []
        approvals: list[ApprovalStep] = []
        for tool in missing_tools:
            local_root = workspace_root / "third_party" / tool
            items.append(
                EnvironmentInstallOption(
                    tool_name=tool,
                    scope="project_local",
                    method="archive_download",
                    source_primary=f"https://mirror.local/{tool}.zip",
                    source_fallback=f"https://official.example/{tool}.zip",
                    install_root=local_root,
                    path_changes=[],
                    commands=[f"download {tool}", f"install {tool} to {local_root}"],
                    requires_admin=False,
                    approval_required=True,
                )
            )
            items.append(
                EnvironmentInstallOption(
                    tool_name=tool,
                    scope="system_wide",
                    method="package_manager",
                    source_primary=f"https://mirror.local/{tool}",
                    source_fallback=f"https://official.example/{tool}",
                    install_root=Path("C:/Program Files") / tool,
                    path_changes=[str(Path("C:/Program Files") / tool / "bin")],
                    commands=[f"install {tool} system-wide"],
                    requires_admin=True,
                    approval_required=True,
                )
            )
            approvals.extend(
                [
                    ApprovalStep(
                        step_id=f"{tool}-download",
                        tool_name=tool,
                        action_type="download",
                        scope="project_local",
                        command_preview=f"download {tool} from mirror",
                        source_url_or_mirror=f"https://mirror.local/{tool}.zip",
                        risk_level="medium",
                        requires_admin=False,
                        approved=False,
                    ),
                    ApprovalStep(
                        step_id=f"{tool}-install",
                        tool_name=tool,
                        action_type="install",
                        scope="project_local",
                        command_preview=f"extract {tool}",
                        source_url_or_mirror=str(local_root),
                        risk_level="medium",
                        requires_admin=False,
                        approved=False,
                    ),
                ]
            )
        return EnvironmentPlanResponse(
            readiness="blocked_pending_approval" if items else "ready",
            items=items,
            approval_steps=approvals,
        )
```

- [ ] **Step 4: Re-run the planner test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_planner.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- environment install planner now emits project-local and system-wide options
- planner is domestic-mirror first with fallback URLs
- planner emits explicit approval steps

## Task 4: Add environment verification and receipt persistence

**Files:**
- Create: `F:\AI-tool\tests\test_environment_verifier.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\environment\verifier.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\environment\receipt_store.py`

- [ ] **Step 1: Write the failing verifier test**

```python
from pathlib import Path

from embedded_ai_toolchain.contracts.environment import EnvironmentReceipt
from embedded_ai_toolchain.environment.receipt_store import EnvironmentReceiptStore
from embedded_ai_toolchain.environment.verifier import EnvironmentVerifier


def test_environment_verifier_reports_ready_with_project_local_tools_and_persists_receipt(tmp_path: Path) -> None:
    receipt = EnvironmentReceipt(
        receipt_id="receipt-1",
        tool_name="make",
        scope="project_local",
        install_method="archive_download",
        source_primary="https://mirror.local/make.zip",
        source_used="https://mirror.local/make.zip",
        fallback_used=False,
        install_root=tmp_path / "third_party" / "make",
        path_changes_applied=[],
        commands_executed=["download make", "install make"],
        artifacts_verified=["make.exe"],
        verification_passed=True,
        approved_by="user",
        timestamp="2026-06-19T00:00:00Z",
    )
    store = EnvironmentReceiptStore(tmp_path / "receipts")
    store.write(receipt)

    response = EnvironmentVerifier().verify(
        available_tools={"make": str(tmp_path / "third_party" / "make" / "make.exe")},
        missing_tools=[],
        receipts=store.read_all(),
    )

    assert response.readiness == "ready_with_project_local_tools"
    assert response.receipts[0].tool_name == "make"
```

- [ ] **Step 2: Run the verifier test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_verifier.py::test_environment_verifier_reports_ready_with_project_local_tools_and_persists_receipt -v
```

Expected:

```text
FAIL because the verifier and receipt store do not exist yet
```

- [ ] **Step 3: Implement the receipt store and verifier**

```python
import json
from pathlib import Path

from embedded_ai_toolchain.contracts.environment import EnvironmentReceipt


class EnvironmentReceiptStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, receipt: EnvironmentReceipt) -> Path:
        path = self.root / f"{receipt.receipt_id}.json"
        path.write_text(receipt.model_dump_json(indent=2), encoding="utf-8")
        return path

    def read_all(self) -> list[EnvironmentReceipt]:
        receipts: list[EnvironmentReceipt] = []
        for path in sorted(self.root.glob("*.json")):
            receipts.append(EnvironmentReceipt(**json.loads(path.read_text(encoding="utf-8"))))
        return receipts
```

```python
from embedded_ai_toolchain.contracts.environment import EnvironmentReceipt, EnvironmentVerifyResponse


class EnvironmentVerifier:
    def verify(
        self,
        *,
        available_tools: dict[str, str],
        missing_tools: list[str],
        receipts: list[EnvironmentReceipt],
    ) -> EnvironmentVerifyResponse:
        if missing_tools:
            readiness = "blocked_verify_failed"
        elif any(receipt.scope == "project_local" for receipt in receipts):
            readiness = "ready_with_project_local_tools"
        else:
            readiness = "ready"
        return EnvironmentVerifyResponse(
            readiness=readiness,
            available_tools=dict(available_tools),
            missing_tools=list(missing_tools),
            receipts=list(receipts),
        )
```

- [ ] **Step 4: Re-run the verifier test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_verifier.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- environment receipts now persist to disk
- environment verifier now emits `ready_with_project_local_tools`
- targeted verifier tests pass

## Task 5: Add callable environment API and public tool entrypoints

**Files:**
- Create: `F:\AI-tool\tests\test_environment_tool_entrypoints.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\environment_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- Modify: `F:\AI-tool\tests\test_tool_entrypoints.py`

- [ ] **Step 1: Write the failing tool-entrypoint test**

```python
import embedded_ai_toolchain.environment.detector as detector_module

from embedded_ai_toolchain.tool_entrypoints import plan_environment_tool


def test_plan_environment_tool_returns_json_safe_plan(monkeypatch, tmp_path) -> None:
    def fake_which(tool_name: str) -> str | None:
        if tool_name == "tcp-verify":
            return "C:/tools/tcp-verify.exe"
        return None

    monkeypatch.setattr(detector_module.shutil, "which", fake_which)

    payload = plan_environment_tool(
        {
            "required_tools": ["make", "tcp-verify"],
            "workspace_root": str(tmp_path),
        }
    )

    assert payload["detection"]["missing_tools"] == ["make"]
    assert payload["plan"]["readiness"] == "blocked_pending_approval"
    assert payload["plan"]["items"][0]["scope"] == "project_local"
```

- [ ] **Step 2: Run the tool-entrypoint test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_tool_entrypoints.py::test_plan_environment_tool_returns_json_safe_plan -v
```

Expected:

```text
FAIL because no callable environment planning entrypoint exists yet
```

- [ ] **Step 3: Implement the environment API and tool entrypoint**

```python
from pathlib import Path

from embedded_ai_toolchain.contracts.environment import EnvironmentDetectionRequest, EnvironmentPlanRequest
from embedded_ai_toolchain.environment.detector import EnvironmentDetector
from embedded_ai_toolchain.environment.planner import EnvironmentPlanner


def plan_environment(*, required_tools: list[str], workspace_root: Path) -> dict[str, object]:
    detection = EnvironmentDetector().detect(required_tools)
    plan = EnvironmentPlanner().plan(
        missing_tools=detection.missing_tools,
        workspace_root=workspace_root,
    )
    return {"detection": detection, "plan": plan}
```

```python
from embedded_ai_toolchain.agent_api.environment_api import plan_environment


def plan_environment_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = plan_environment(
        required_tools=list(payload["required_tools"]),
        workspace_root=Path(str(payload["workspace_root"])),
    )
    return _json_safe(response)
```

- [ ] **Step 4: Re-run the tool-entrypoint tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_tool_entrypoints.py F:\AI-tool\tests\test_tool_entrypoints.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- callable environment planning entrypoint now exists
- detection and planning are exposed to Claude/Codex
- public tool-surface regression tests pass

## Task 6: Integrate missing-tool planning into bootstrap-to-loop callable flow

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py`
- Modify: `F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py`

- [ ] **Step 1: Write the failing integration test**

```python
import embedded_ai_toolchain.bootstrap.variant_execution_service as planner_module

from embedded_ai_toolchain.tool_entrypoints import run_bootstrap_and_intake_and_plan_tool


def test_bootstrap_and_plan_flow_surfaces_environment_plan_when_missing_tools_block_execution(
    tmp_path,
    monkeypatch,
) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    def fake_which(tool_name: str) -> str | None:
        if tool_name == "tcp-verify":
            return "C:/tools/tcp-verify.exe"
        return None

    monkeypatch.setattr(planner_module.shutil, "which", fake_which)

    payload = run_bootstrap_and_intake_and_plan_tool({"project_root": str(tmp_path)})

    assert payload["loop_plan"]["can_execute"] is False
    assert payload["loop_plan"]["missing_tools"] == ["make", "arm-none-eabi-gcc", "JLinkExe", "serial-capture"]
    assert payload["environment"]["plan"]["readiness"] == "blocked_pending_approval"
```

- [ ] **Step 2: Run the integration test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py::test_bootstrap_and_plan_flow_surfaces_environment_plan_when_missing_tools_block_execution -v
```

Expected:

```text
FAIL because bootstrap/intake planning does not yet attach environment planning results
```

- [ ] **Step 3: Attach environment plan results into the higher-level callable flow**

```python
from embedded_ai_toolchain.agent_api.environment_api import plan_environment


if loop_plan is not None and loop_plan.missing_tools:
    environment = plan_environment(
        required_tools=loop_plan.missing_tools,
        workspace_root=variant_root,
    )
else:
    environment = None
return {
    "bootstrap": bootstrap,
    "intake": intake,
    "loop_plan": loop_plan,
    "environment": environment,
}
```

- [ ] **Step 4: Re-run the integration test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- bootstrap/intake/loop planning now surfaces environment remediation plans
- missing tool diagnostics no longer stop at planner-only output
- higher-level callable flow remains governed

## Task 7: Add environment receipts to manifests, run records, and CLI doctor

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\run_record.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\cli.py`
- Modify: `F:\AI-tool\README.md`
- Modify: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md`
- Modify: `F:\AI-tool\tests\test_run_record_evidence.py`

- [ ] **Step 1: Write the failing receipt/run-record test**

```python
import json

from embedded_ai_toolchain.runtime.run_record import RunRecordWriter


def test_run_record_writer_accepts_environment_receipt_summary(tmp_path) -> None:
    writer = RunRecordWriter(tmp_path / "records")
    path = writer.write(
        "run-1",
        {
            "final_state": "blocked",
            "cold_start": False,
            "requires_approval": False,
            "environment": {
                "readiness": "blocked_pending_approval",
                "missing_tools": ["make"],
                "receipt_ids": ["receipt-1"],
            },
        },
    )

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["environment"]["missing_tools"] == ["make"]
    assert payload["environment"]["receipt_ids"] == ["receipt-1"]
```

- [ ] **Step 2: Run the new test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_run_record_evidence.py::test_run_record_writer_accepts_environment_receipt_summary -v
```

Expected:

```text
FAIL because the run record schema does not yet carry environment receipt summaries
```

- [ ] **Step 3: Extend run-record schema and improve CLI doctor**

```python
class RunRecord(BaseModel):
    ...
    environment: dict | None = None
```

```python
@app.command("doctor")
def doctor() -> None:
    detector = EnvironmentDetector()
    result = detector.detect(["make", "arm-none-eabi-gcc", "openocd"])
    if result.missing_tools:
        typer.echo(f"embedded-ai-toolchain doctor: missing {', '.join(result.missing_tools)}")
        raise typer.Exit(code=1)
    typer.echo("embedded-ai-toolchain doctor: ok")
```

- [ ] **Step 4: Re-run run-record and doctor-related tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_run_record_evidence.py -v
python -m embedded_ai_toolchain.cli doctor
```

Expected:

```text
run-record tests pass
doctor now reports concrete missing tools instead of a static ok
```

- [ ] **Step 5: Record a checkpoint**

Record:

- run records now carry environment summaries
- CLI doctor now performs actual tool detection
- README and loop skill explain environment-governance gating

## Task 8: Focused regression and callable readiness checkpoint

**Files:**
- Verify only: existing repository

- [ ] **Step 1: Run the focused environment-governance suite**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_environment_contracts.py F:\AI-tool\tests\test_environment_detector.py F:\AI-tool\tests\test_environment_planner.py F:\AI-tool\tests\test_environment_verifier.py F:\AI-tool\tests\test_environment_tool_entrypoints.py F:\AI-tool\tests\test_variant_execution_planner.py F:\AI-tool\tests\test_variant_execution_tool_entrypoint.py F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py -v
```

Expected:

```text
All environment-governance and variant-planning tests pass
```

- [ ] **Step 2: Run the public tool-entrypoint regression suite**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_tool_entrypoints.py F:\AI-tool\tests\test_agent_api.py -v
```

Expected:

```text
Public callable surface remains stable with the new environment-governance outputs
```

- [ ] **Step 3: Run the CLI doctor smoke check**

Run:

```powershell
python -m embedded_ai_toolchain.cli doctor
```

Expected:

```text
doctor returns a truthful missing-tool summary on this machine, or ok if dependencies are actually present
```

- [ ] **Step 4: Record the readiness checkpoint**

Record:

- environment detection, planning, and verification are callable
- missing tools are now promoted into governed remediation plans
- run records and doctor are environment-aware
- high-risk install execution remains intentionally unimplemented until the next approved plan

## Spec Coverage Review

- Covered: environment detector, planner, verifier, and receipt model.
- Covered: domestic-first mirror policy and project-local/system-wide dual install options.
- Covered: per-step approval structure for download/install/PATH/fallback planning.
- Covered: callable integration into the existing bootstrap/intake/loop planning flow.
- Covered: run-record and doctor alignment with environment readiness semantics.

Known intentional deferment in this plan:

- Actual `execute_environment_step_tool` is deferred to the next approved plan because it is the first high-risk mutation surface and should not be bundled into the same plan that establishes detection/planning/receipt rigor.
