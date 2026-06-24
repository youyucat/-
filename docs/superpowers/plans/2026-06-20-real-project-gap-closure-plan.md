# Real Project Gap Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the four highest-risk gaps found during real-hardware testing: native Keil project build support, Phase 0 metadata conflict blocking, request-response serial verification, and first-class LCD/UI oracle scaffolding.

**Architecture:** Extend the current callable kernel instead of replacing it. Add one focused adapter for Keil/legacy outputs, strengthen bootstrap/intake with cross-source consistency checks, promote serial verification from passive log capture to protocol-aware request/response validation, and introduce LCD oracle contracts as governed verification definitions instead of ad-hoc task logic.

**Tech Stack:** Python 3.12, Pydantic models, pytest, existing `embedded_ai_toolchain` bootstrap/intake/orchestrator/runtime modules, Windows-hosted J-Link/Keil environments.

---

## File Map

- Create: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\keil_mdk.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\uvproj_parser.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\verification.py`
- Create: `F:\AI-tool\tests\test_keil_mdk_adapter.py`
- Create: `F:\AI-tool\tests\test_project_metadata_conflicts.py`
- Create: `F:\AI-tool\tests\test_serial_request_response_tool.py`
- Create: `F:\AI-tool\tests\test_lcd_oracle_contracts.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\serial_capture.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\detector.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\bootstrap.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\variant_execution.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\intake\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tools\serial_capture.py`
- Modify: `F:\AI-tool\tests\test_bootstrap_detector.py`
- Modify: `F:\AI-tool\tests\test_variant_execution_planner.py`
- Modify: `F:\AI-tool\tests\test_acceptance_variant_generator.py`
- Modify: `F:\AI-tool\README.md`

### Task 1: Native Keil Project Build And Artifact Resolution

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\keil_mdk.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py`
- Create: `F:\AI-tool\tests\test_keil_mdk_adapter.py`
- Modify: `F:\AI-tool\tests\test_variant_execution_planner.py`

- [ ] **Step 1: Write the failing Keil adapter tests**

```python
from pathlib import Path

from embedded_ai_toolchain.adapters.real.keil_mdk import KeilMdkAdapter


def test_keil_adapter_builds_uv4_command(tmp_path: Path) -> None:
    project = tmp_path / "demo.uvprojx"
    project.write_text("<Project />", encoding="utf-8")

    command = KeilMdkAdapter().build_command(str(project), uv4_executable=r"C:\Keil\UV4\UV4.exe")

    assert command == [r"C:\Keil\UV4\UV4.exe", "-b", str(project)]


def test_keil_adapter_prefers_existing_hex_before_arm_gcc_variant() -> None:
    artifacts = {
        "hex": r"F:\demo\MDK-ARM\output\demo.hex",
        "axf": r"F:\demo\MDK-ARM\output\demo.axf",
    }

    selected = KeilMdkAdapter().select_flash_artifact(artifacts)

    assert selected == r"F:\demo\MDK-ARM\output\demo.hex"
```

- [ ] **Step 2: Run the Keil adapter tests to verify they fail**

Run: `python -m pytest F:\AI-tool\tests\test_keil_mdk_adapter.py -q`
Expected: FAIL because `embedded_ai_toolchain.adapters.real.keil_mdk` does not exist yet.

- [ ] **Step 3: Implement the minimal Keil adapter**

```python
class KeilMdkAdapter:
    def build_command(self, uvprojx: str, *, uv4_executable: str = "UV4.exe") -> list[str]:
        return [uv4_executable, "-b", uvprojx]

    def select_flash_artifact(self, artifacts: dict[str, str | None]) -> str | None:
        for key in ("hex", "bin", "axf", "elf"):
            value = artifacts.get(key)
            if value:
                return value
        return None
```

- [ ] **Step 4: Wire Keil build selection into the real bundle**

```python
if self.build_backend == "keil-mdk":
    return self.keil_mdk.build_command(self.makefile, uv4_executable=self.make_executable or "UV4.exe")
return self.arm_gcc.build_command(self.makefile, make_executable=self.make_executable)
```

- [ ] **Step 5: Extend variant planning so a detected Keil project can emit `uvprojx`, `uv4_executable`, and an existing flash artifact**

```python
{
    "build_backend": "keil-mdk",
    "uvprojx": "MDK-ARM/OV_Watch.uvprojx",
    "firmware_hex": "MDK-ARM/output/OV_Watch_NoBoot.hex",
}
```

- [ ] **Step 6: Run focused tests**

Run: `python -m pytest F:\AI-tool\tests\test_keil_mdk_adapter.py F:\AI-tool\tests\test_variant_execution_planner.py -q`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add F:\AI-tool\src\embedded_ai_toolchain\adapters\real\keil_mdk.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py F:\AI-tool\tests\test_keil_mdk_adapter.py F:\AI-tool\tests\test_variant_execution_planner.py
git commit -m "feat: add native keil project build planning"
```

### Task 2: Phase 0 Metadata Conflict Hard Gate

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\uvproj_parser.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\detector.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\bootstrap.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\intake\service.py`
- Create: `F:\AI-tool\tests\test_project_metadata_conflicts.py`
- Modify: `F:\AI-tool\tests\test_bootstrap_detector.py`

- [ ] **Step 1: Write the failing conflict detection tests**

```python
from pathlib import Path

from embedded_ai_toolchain.bootstrap.detector import ProjectDetector


def test_detector_reports_chip_conflict_between_ioc_and_uvprojx(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.CPN=STM32F411CEU6\nMcu.Name=STM32F411C(C-E)Ux\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project><Targets><Target><TargetOption><TargetCommonOption><Device>STM32F411RETx</Device></TargetCommonOption></TargetOption></Target></Targets></Project>", encoding="utf-8")

    result = ProjectDetector().detect(tmp_path)

    assert "chip_identity_conflict" in result.conflict_keys
```

- [ ] **Step 2: Run the detector tests to verify they fail**

Run: `python -m pytest F:\AI-tool\tests\test_project_metadata_conflicts.py F:\AI-tool\tests\test_bootstrap_detector.py -q`
Expected: FAIL because `conflict_keys` is not present and uvproj parsing is missing.

- [ ] **Step 3: Add minimal `uvprojx` parser support**

```python
import xml.etree.ElementTree as ET


def parse_uvprojx_device(path: Path) -> str | None:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    node = root.find(".//Device")
    return node.text if node is not None else None
```

- [ ] **Step 4: Extend bootstrap contracts with explicit conflict reporting**

```python
class BootstrapDetectionResult(BaseModel):
    ...
    project_device: str | None = None
    conflict_keys: list[str] = Field(default_factory=list)
```

- [ ] **Step 5: Mark chip mismatch as a blocking conflict in detector/intake**

```python
if chip_part_number and project_device and chip_part_number not in project_device.upper():
    conflicts.append("chip_identity_conflict")
```

- [ ] **Step 6: Make intake reject conflict keys exactly like blocking unknowns**

```python
if conflict_keys:
    raise ValueError(f"blocking conflicts: {conflict_keys}")
```

- [ ] **Step 7: Run focused tests**

Run: `python -m pytest F:\AI-tool\tests\test_project_metadata_conflicts.py F:\AI-tool\tests\test_bootstrap_detector.py -q`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add F:\AI-tool\src\embedded_ai_toolchain\bootstrap\uvproj_parser.py F:\AI-tool\src\embedded_ai_toolchain\bootstrap\detector.py F:\AI-tool\src\embedded_ai_toolchain\contracts\bootstrap.py F:\AI-tool\src\embedded_ai_toolchain\intake\service.py F:\AI-tool\tests\test_project_metadata_conflicts.py F:\AI-tool\tests\test_bootstrap_detector.py
git commit -m "feat: block phase0 on project metadata conflicts"
```

### Task 3: Request-Response Serial Oracle

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tools\serial_capture.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\serial_capture.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\verification.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py`
- Create: `F:\AI-tool\tests\test_serial_request_response_tool.py`
- Modify: `F:\AI-tool\tests\test_variant_execution_planner.py`

- [ ] **Step 1: Write the failing request-response serial tests**

```python
from io import StringIO

from embedded_ai_toolchain.tools.serial_capture import capture_stream


class EchoSerial:
    def __init__(self) -> None:
        self.writes: list[bytes] = []
        self.responses = [b"OK\r\n"]

    @property
    def in_waiting(self) -> int:
        return len(self.responses[0]) if self.responses else 0

    def write(self, data: bytes) -> int:
        self.writes.append(data)
        return len(data)

    def flush(self) -> None:
        return None

    def read(self, size: int) -> bytes:
        return self.responses.pop(0) if self.responses else b""


def test_capture_stream_can_send_request_before_waiting_for_response() -> None:
    serial_port = EchoSerial()
    out = StringIO()
    err = StringIO()

    rc = capture_stream(serial_port, timeout=1.0, expect="OK", request="OV", stdout=out, stderr=err)

    assert rc == 0
    assert serial_port.writes == [b"OV"]
    assert "OK" in out.getvalue()
```

- [ ] **Step 2: Run the serial oracle tests to verify they fail**

Run: `python -m pytest F:\AI-tool\tests\test_serial_request_response_tool.py -q`
Expected: FAIL because `capture_stream()` does not accept a `request` argument.

- [ ] **Step 3: Add request/response support to the serial tool**

```python
def capture_stream(..., request: str | None = None, ...):
    if request:
        ser.write(request.encode("utf-8"))
        ser.flush()
```

- [ ] **Step 4: Propagate request/response fields through the adapter and variant planner**

```python
if request:
    command.extend(["--request", request])
```

- [ ] **Step 5: Define a governed verification contract model**

```python
class SerialOracle(BaseModel):
    port: str
    baudrate: int
    request: str | None = None
    expect: str
```

- [ ] **Step 6: Add an integration case for the watch protocol**

```python
assert response.loop_request.serial_request == "OV"
assert response.loop_request.serial_expect == "OK"
```

- [ ] **Step 7: Run focused tests**

Run: `python -m pytest F:\AI-tool\tests\test_serial_request_response_tool.py F:\AI-tool\tests\test_variant_execution_planner.py -q`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add F:\AI-tool\src\embedded_ai_toolchain\tools\serial_capture.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\serial_capture.py F:\AI-tool\src\embedded_ai_toolchain\contracts\verification.py F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_execution_service.py F:\AI-tool\tests\test_serial_request_response_tool.py F:\AI-tool\tests\test_variant_execution_planner.py
git commit -m "feat: add request response serial verification"
```

### Task 4: LCD/UI Oracle Scaffolding

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\verification.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\variant_execution.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- Create: `F:\AI-tool\tests\test_lcd_oracle_contracts.py`
- Modify: `F:\AI-tool\README.md`

- [ ] **Step 1: Write the failing LCD oracle contract tests**

```python
from embedded_ai_toolchain.contracts.verification import LcdOracle


def test_lcd_oracle_requires_explicit_mode_and_expectation() -> None:
    oracle = LcdOracle(mode="screen_text", expect_text="Welcome!")

    assert oracle.mode == "screen_text"
    assert oracle.expect_text == "Welcome!"
```

- [ ] **Step 2: Run the LCD contract tests to verify they fail**

Run: `python -m pytest F:\AI-tool\tests\test_lcd_oracle_contracts.py -q`
Expected: FAIL because `LcdOracle` does not exist yet.

- [ ] **Step 3: Add the first governed LCD oracle model**

```python
class LcdOracle(BaseModel):
    mode: Literal["screen_text", "framebuffer", "manual_observation"]
    expect_text: str | None = None
    capture_source: str | None = None
```

- [ ] **Step 4: Thread the model into variant execution without forcing runtime implementation yet**

```python
class VariantExecutionRequest(BaseModel):
    ...
    verification_contract: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 5: Document support boundary clearly**

```markdown
- `screen_text`: supported as a governed contract shape, runtime capture still project-specific
- `manual_observation`: allowed as checkpoint mode, not full-auto closure
```

- [ ] **Step 6: Run focused tests**

Run: `python -m pytest F:\AI-tool\tests\test_lcd_oracle_contracts.py -q`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\verification.py F:\AI-tool\src\embedded_ai_toolchain\contracts\variant_execution.py F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py F:\AI-tool\tests\test_lcd_oracle_contracts.py F:\AI-tool\README.md
git commit -m "feat: add lcd oracle contract scaffolding"
```

### Task 5: Full Regression And Real-Hardware Recheck

**Files:**
- Modify: `F:\AI-tool\README.md`
- Test: `F:\AI-tool\tests\`

- [ ] **Step 1: Run all focused suites touched by the four gap closures**

Run: `python -m pytest F:\AI-tool\tests\test_keil_mdk_adapter.py F:\AI-tool\tests\test_project_metadata_conflicts.py F:\AI-tool\tests\test_serial_request_response_tool.py F:\AI-tool\tests\test_lcd_oracle_contracts.py F:\AI-tool\tests\test_bootstrap_detector.py F:\AI-tool\tests\test_variant_execution_planner.py -q`
Expected: PASS

- [ ] **Step 2: Run the full test suite**

Run: `python -m pytest -q`
Expected: PASS

- [ ] **Step 3: Re-run the real watch smoke path**

Run:

```powershell
python -m embedded_ai_toolchain.tools.serial_capture --port COM7 --baudrate 115200 --timeout 3
```

Expected: serial output contains `MessageSendTask rest words`.

- [ ] **Step 4: Re-run the real request-response path**

Run:

```powershell
@'
import serial, time
with serial.Serial('COM7', 115200, timeout=0.5) as s:
    s.write(b'OV')
    s.flush()
    time.sleep(1)
    print(s.read(256).decode('utf-8', errors='replace'))
'@ | python -
```

Expected: response contains `OK`.

- [ ] **Step 5: Commit**

```bash
git add F:\AI-tool\README.md
git commit -m "test: verify real project gap closures"
```

## Self-Review

- Spec coverage: this plan addresses the four issues found in real-project testing: native Keil build support, Phase 0 chip conflict blocking, serial protocol verification, and LCD oracle scaffolding.
- Placeholder scan: no `TODO`/`TBD` placeholders remain; each task has explicit files, commands, and expected results.
- Type consistency: `serial_request`, `conflict_keys`, `LcdOracle`, and `KeilMdkAdapter` are used consistently across the planned changes.
