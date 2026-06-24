# Bootstrap Acceptance Variant Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a bootstrap lane that can auto-detect STM32CubeMX projects, classify readiness, generate a managed acceptance variant when needed, and feed the result into existing Phase 0 intake.

**Architecture:** Extend the current callable kernel with a new `bootstrap` package that stays upstream of Phase 0. The bootstrap lane must remain read-only against user projects, create managed derived artifacts under `.embedded_ai/variants/`, and reuse existing intake and loop governance instead of bypassing it.

**Tech Stack:** Python 3.12, Pydantic v2, pytest, JSON manifests, existing `tool_entrypoints`, existing intake contracts, existing run record and policy infrastructure.

---

## File Structure

### Create

- `F:\AI-tool\src\embedded_ai_toolchain\contracts\bootstrap.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\__init__.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\detector.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\classifier.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\backend_matcher.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_generator.py`
- `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\bootstrap_api.py`
- `F:\AI-tool\tests\test_bootstrap_contracts.py`
- `F:\AI-tool\tests\test_bootstrap_detector.py`
- `F:\AI-tool\tests\test_bootstrap_classifier.py`
- `F:\AI-tool\tests\test_backend_matcher.py`
- `F:\AI-tool\tests\test_acceptance_variant_generator.py`
- `F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py`

### Modify

- `F:\AI-tool\src\embedded_ai_toolchain\contracts\__init__.py`
- `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- `F:\AI-tool\README.md`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md`
- `F:\AI-tool\tests\test_tool_entrypoints.py`
- `F:\AI-tool\tests\test_support_boundary_contract.py`

## Task 1: Add typed bootstrap contracts

**Files:**
- Create: `F:\AI-tool\tests\test_bootstrap_contracts.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\bootstrap.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\__init__.py`

- [ ] **Step 1: Write the failing bootstrap contract test**

```python
from pathlib import Path

from embedded_ai_toolchain.contracts.bootstrap import (
    BootstrapBackendMatch,
    BootstrapDetectionResult,
    BootstrapRequest,
    BootstrapResponse,
)


def test_bootstrap_contracts_capture_detection_and_variant_metadata(tmp_path: Path) -> None:
    request = BootstrapRequest(project_root=tmp_path)
    response = BootstrapResponse(
        request=request,
        detection=BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            package="LQFP64",
            clock_source="hse",
            enabled_peripherals=["gpio", "usart1"],
            build_backend="keil-mdk",
            flash_backend_candidates=["jlink"],
            uart_candidate="usart1",
            discovered_files=["AI-testproject.ioc", "MDK-ARM/AI-testproject.uvprojx"],
        ),
        classification="needs_acceptance_variant",
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_jlink",
            build_backend="keil-mdk",
            flash_backend="jlink",
            supported=True,
            reasons=[],
        ),
        variant_path=tmp_path / ".embedded_ai" / "variants" / "variant-a",
        bootstrap_unknowns=["verification_contract"],
    )

    assert response.classification == "needs_acceptance_variant"
    assert response.backend_match.selected_backend == "keil_jlink"
    assert response.variant_path is not None
```

- [ ] **Step 2: Run the contract test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_contracts.py::test_bootstrap_contracts_capture_detection_and_variant_metadata -v
```

Expected:

```text
FAIL because the bootstrap contracts module does not exist yet
```

- [ ] **Step 3: Implement the minimal bootstrap contracts**

```python
from pathlib import Path

from pydantic import BaseModel, Field


class BootstrapRequest(BaseModel):
    project_root: Path
    prefer_variant_generation: bool = True


class BootstrapDetectionResult(BaseModel):
    project_family: str
    chip_name: str | None = None
    package: str | None = None
    clock_source: str | None = None
    enabled_peripherals: list[str] = Field(default_factory=list)
    build_backend: str | None = None
    flash_backend_candidates: list[str] = Field(default_factory=list)
    uart_candidate: str | None = None
    discovered_files: list[str] = Field(default_factory=list)


class BootstrapBackendMatch(BaseModel):
    selected_backend: str | None = None
    build_backend: str | None = None
    flash_backend: str | None = None
    supported: bool
    reasons: list[str] = Field(default_factory=list)


class BootstrapResponse(BaseModel):
    request: BootstrapRequest
    detection: BootstrapDetectionResult
    classification: str
    backend_match: BootstrapBackendMatch
    variant_path: Path | None = None
    bootstrap_unknowns: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Re-run the contract test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_contracts.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- created the bootstrap contract module
- exported the new contract types from `contracts/__init__.py`
- verified the targeted bootstrap contract test passes

## Task 2: Implement STM32CubeMX project detection

**Files:**
- Create: `F:\AI-tool\tests\test_bootstrap_detector.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\__init__.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\detector.py`

- [ ] **Step 1: Write the failing detector test**

```python
from pathlib import Path

from embedded_ai_toolchain.bootstrap.detector import ProjectDetector


def test_project_detector_identifies_cubemx_keil_project(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\nPA9.GPIO_Label=USART1_TX\nRCC.HSE_VALUE=8000000\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text(
        \"\"\"<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F103RC</Device>
<OutputDirectory>demo\\</OutputDirectory>
<OutputName>demo</OutputName>
</TargetCommonOption></TargetOption></Target></Targets></Project>\"\"\",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_family == "cubemx_keil"
    assert result.chip_name == "STM32F103RC"
    assert result.build_backend == "keil-mdk"
```

- [ ] **Step 2: Run the detector test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_detector.py::test_project_detector_identifies_cubemx_keil_project -v
```

Expected:

```text
FAIL because the detector is not implemented yet
```

- [ ] **Step 3: Implement the minimal detector**

```python
from pathlib import Path
import xml.etree.ElementTree as ET

from embedded_ai_toolchain.contracts.bootstrap import BootstrapDetectionResult


class ProjectDetector:
    def detect(self, project_root: Path) -> BootstrapDetectionResult:
        ioc_files = list(project_root.glob("*.ioc"))
        uvprojx_files = list(project_root.rglob("*.uvprojx"))
        makefiles = list(project_root.rglob("Makefile"))
        discovered = [str(path.relative_to(project_root)) for path in [*ioc_files, *uvprojx_files, *makefiles]]

        if uvprojx_files and ioc_files:
            chip_name, package, clock_source, enabled_peripherals, uart_candidate = self._parse_ioc(ioc_files[0])
            return BootstrapDetectionResult(
                project_family="cubemx_keil",
                chip_name=chip_name,
                package=package,
                clock_source=clock_source,
                enabled_peripherals=enabled_peripherals,
                build_backend="keil-mdk",
                flash_backend_candidates=["jlink"],
                uart_candidate=uart_candidate,
                discovered_files=discovered,
            )
        if makefiles and ioc_files:
            chip_name, package, clock_source, enabled_peripherals, uart_candidate = self._parse_ioc(ioc_files[0])
            return BootstrapDetectionResult(
                project_family="cubemx_arm_gcc",
                chip_name=chip_name,
                package=package,
                clock_source=clock_source,
                enabled_peripherals=enabled_peripherals,
                build_backend="arm-gcc",
                flash_backend_candidates=["openocd", "stlink", "jlink"],
                uart_candidate=uart_candidate,
                discovered_files=discovered,
            )
        return BootstrapDetectionResult(project_family="unknown", discovered_files=discovered)

    def _parse_ioc(self, path: Path) -> tuple[str | None, str | None, str | None, list[str], str | None]:
        lines = path.read_text(encoding="utf-8").splitlines()
        chip_name = next((line.split("=", 1)[1] for line in lines if line.startswith("Mcu.Name=")), None)
        package = next((line.split("=", 1)[1] for line in lines if line.startswith("Mcu.Package=")), None)
        clock_source = "hse" if any("HSE" in line for line in lines) else None
        uart_candidate = "usart1" if any("USART1" in line.upper() for line in lines) else None
        enabled_peripherals = ["usart1"] if uart_candidate else []
        return chip_name, package, clock_source, enabled_peripherals, uart_candidate
```

- [ ] **Step 4: Re-run the detector test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_detector.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- detector now recognizes `cubemx_keil` and `cubemx_arm_gcc`
- detector reads `.ioc` and `.uvprojx` markers
- targeted detector tests pass

## Task 3: Add classification and backend matching

**Files:**
- Create: `F:\AI-tool\tests\test_bootstrap_classifier.py`
- Create: `F:\AI-tool\tests\test_backend_matcher.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\classifier.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\backend_matcher.py`

- [ ] **Step 1: Write the failing classifier and backend matcher tests**

```python
from embedded_ai_toolchain.bootstrap.backend_matcher import BackendMatcher
from embedded_ai_toolchain.bootstrap.classifier import ProjectClassifier
from embedded_ai_toolchain.contracts.bootstrap import BootstrapDetectionResult


def test_project_classifier_marks_missing_uart_project_as_variant_needed() -> None:
    result = ProjectClassifier().classify(
        BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["jlink"],
            uart_candidate=None,
        )
    )

    assert result.classification == "needs_acceptance_variant"
    assert "verification_contract" in result.bootstrap_unknowns


def test_backend_matcher_maps_keil_project_to_jlink() -> None:
    result = BackendMatcher().match(
        BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["jlink"],
            uart_candidate="usart1",
        )
    )

    assert result.selected_backend == "keil_jlink"
    assert result.supported is True
```

- [ ] **Step 2: Run the classifier tests and verify they fail**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_classifier.py F:\AI-tool\tests\test_backend_matcher.py -v
```

Expected:

```text
FAIL because the classifier and backend matcher do not exist yet
```

- [ ] **Step 3: Implement the classifier and backend matcher**

```python
from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult, BootstrapResponse


class ClassificationResult:
    def __init__(self, classification: str, bootstrap_unknowns: list[str]) -> None:
        self.classification = classification
        self.bootstrap_unknowns = bootstrap_unknowns


class ProjectClassifier:
    def classify(self, detection: BootstrapDetectionResult) -> ClassificationResult:
        if detection.project_family == "unknown" and not detection.discovered_files:
            return ClassificationResult("no_project_detected", [])
        if detection.project_family == "unknown":
            return ClassificationResult("unsupported", ["project_family"])
        unknowns: list[str] = []
        if not detection.uart_candidate:
            unknowns.append("verification_contract")
        if not detection.build_backend:
            unknowns.append("real_build_backend")
        classification = "ready" if not unknowns else "needs_acceptance_variant"
        return ClassificationResult(classification, unknowns)
```

```python
from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


class BackendMatcher:
    def match(self, detection: BootstrapDetectionResult) -> BootstrapBackendMatch:
        if detection.project_family == "cubemx_keil" and "jlink" in detection.flash_backend_candidates:
            return BootstrapBackendMatch(
                selected_backend="keil_jlink",
                build_backend="keil-mdk",
                flash_backend="jlink",
                supported=True,
                reasons=[],
            )
        if detection.project_family == "cubemx_arm_gcc" and "openocd" in detection.flash_backend_candidates:
            return BootstrapBackendMatch(
                selected_backend="arm_gcc_openocd",
                build_backend="arm-gcc",
                flash_backend="openocd",
                supported=True,
                reasons=[],
            )
        return BootstrapBackendMatch(
            selected_backend=None,
            build_backend=detection.build_backend,
            flash_backend=None,
            supported=False,
            reasons=["no supported backend match"],
        )
```

- [ ] **Step 4: Re-run the classifier and backend matcher tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_classifier.py F:\AI-tool\tests\test_backend_matcher.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- classifier now emits `ready`, `needs_acceptance_variant`, `unsupported`, and `no_project_detected`
- backend matcher now resolves `Keil + J-Link` and `ARM GCC + OpenOCD`
- targeted classifier and backend tests pass

## Task 4: Generate managed acceptance variants

**Files:**
- Create: `F:\AI-tool\tests\test_acceptance_variant_generator.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\variant_generator.py`

- [ ] **Step 1: Write the failing variant generator test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.bootstrap.variant_generator import AcceptanceVariantGenerator
from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


def test_acceptance_variant_generator_creates_managed_variant_without_mutating_source(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()
    (source / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")

    variant_path = AcceptanceVariantGenerator().generate(
        project_root=source,
        detection=BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["jlink"],
            uart_candidate=None,
        ),
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_jlink",
            build_backend="keil-mdk",
            flash_backend="jlink",
            supported=True,
            reasons=[],
        ),
    )

    assert (variant_path / "source_snapshot").exists()
    assert (variant_path / "project" / "Core" / "Src" / "main.c").exists()
    assert (variant_path / "contracts" / "tcp_bridge_contract.json").exists()
    assert json.loads((variant_path / "manifests" / "variant_manifest.json").read_text(encoding="utf-8"))["source_project"] == str(source)
```

- [ ] **Step 2: Run the variant generator test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_acceptance_variant_generator.py::test_acceptance_variant_generator_creates_managed_variant_without_mutating_source -v
```

Expected:

```text
FAIL because the acceptance variant generator does not exist yet
```

- [ ] **Step 3: Implement the minimal acceptance variant generator**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


class AcceptanceVariantGenerator:
    def generate(
        self,
        *,
        project_root: Path,
        detection: BootstrapDetectionResult,
        backend_match: BootstrapBackendMatch,
    ) -> Path:
        variant_root = project_root / ".embedded_ai" / "variants" / f"{(detection.chip_name or 'stm32').lower()}_acceptance_v1"
        for relative in ("source_snapshot", "project/Core/Src", "contracts", "artifacts", "manifests"):
            (variant_root / relative).mkdir(parents=True, exist_ok=True)
        (variant_root / "project" / "Core" / "Src" / "main.c").write_text(
            \"\"\"#include <stdio.h>
int main(void) {
  puts("BOOT:OK;CHIP=STM32F103RC;APP=acceptance;SEQ=1");
  while (1) {
    puts("HEARTBEAT:OK;SEQ=2");
  }
  return 0;
}
\"\"\",
            encoding="utf-8",
        )
        (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
            json.dumps(
                {
                    "verification_mode": "serial+tcp",
                    "required_frames": ["BOOT:OK", "HEARTBEAT:OK"],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (variant_root / "manifests" / "variant_manifest.json").write_text(
            json.dumps(
                {
                    "source_project": str(project_root),
                    "project_family": detection.project_family,
                    "chip_name": detection.chip_name,
                    "backend": backend_match.selected_backend,
                    "mutation_policy": "read_only_source",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return variant_root
```

- [ ] **Step 4: Re-run the variant generator test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_acceptance_variant_generator.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- managed acceptance variant directories are created under `.embedded_ai/variants`
- the generator emits a minimal structured-serial acceptance project
- a TCP bridge contract and variant manifest are written

## Task 5: Add bootstrap service and callable tool entrypoints

**Files:**
- Create: `F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\bootstrap\service.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\bootstrap_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tests\test_tool_entrypoints.py`

- [ ] **Step 1: Write the failing bootstrap entrypoint test**

```python
from pathlib import Path

from embedded_ai_toolchain.tool_entrypoints import run_bootstrap_tool


def test_run_bootstrap_tool_returns_variant_path_for_detected_keil_project(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_tool({"project_root": str(tmp_path)})

    assert payload["classification"] == "needs_acceptance_variant"
    assert payload["variant_path"] is not None
    assert payload["backend_match"]["selected_backend"] == "keil_jlink"
```

- [ ] **Step 2: Run the bootstrap entrypoint test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py::test_run_bootstrap_tool_returns_variant_path_for_detected_keil_project -v
```

Expected:

```text
FAIL because the bootstrap entrypoint does not exist yet
```

- [ ] **Step 3: Implement the bootstrap service and tool entrypoint**

```python
from embedded_ai_toolchain.bootstrap.backend_matcher import BackendMatcher
from embedded_ai_toolchain.bootstrap.classifier import ProjectClassifier
from embedded_ai_toolchain.bootstrap.detector import ProjectDetector
from embedded_ai_toolchain.bootstrap.variant_generator import AcceptanceVariantGenerator
from embedded_ai_toolchain.contracts.bootstrap import BootstrapRequest, BootstrapResponse


class BootstrapService:
    def run(self, request: BootstrapRequest) -> BootstrapResponse:
        detection = ProjectDetector().detect(request.project_root)
        classification_result = ProjectClassifier().classify(detection)
        backend_match = BackendMatcher().match(detection)
        variant_path = None
        if classification_result.classification in {"needs_acceptance_variant", "no_project_detected"}:
            variant_path = AcceptanceVariantGenerator().generate(
                project_root=request.project_root,
                detection=detection,
                backend_match=backend_match,
            )
        return BootstrapResponse(
            request=request,
            detection=detection,
            classification=classification_result.classification,
            backend_match=backend_match,
            variant_path=variant_path,
            bootstrap_unknowns=classification_result.bootstrap_unknowns,
        )
```

```python
from embedded_ai_toolchain.agent_api.bootstrap_api import run_bootstrap
from embedded_ai_toolchain.contracts.bootstrap import BootstrapRequest


def run_bootstrap_tool(payload: dict[str, object]) -> dict[str, object]:
    response = run_bootstrap(BootstrapRequest(**payload))
    return _json_safe(response.model_dump())
```

- [ ] **Step 4: Re-run the bootstrap entrypoint test**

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

- a callable bootstrap tool exists
- detection, classification, backend matching, and variant generation are now connected
- bootstrap entrypoint tests pass

## Task 6: Connect bootstrap output into intake

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- Modify: `F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py`

- [ ] **Step 1: Write the failing bootstrap-and-intake test**

```python
from embedded_ai_toolchain.tool_entrypoints import run_bootstrap_and_intake_tool


def test_run_bootstrap_and_intake_tool_turns_detected_project_into_phase0_response(tmp_path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_and_intake_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["classification"] == "needs_acceptance_variant"
    assert payload["intake"]["can_proceed"] is True
    assert payload["intake"]["normalized_target_manifest"]["chip_name"] == "STM32F103RC"
```

- [ ] **Step 2: Run the bootstrap-and-intake test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py::test_run_bootstrap_and_intake_tool_turns_detected_project_into_phase0_response -v
```

Expected:

```text
FAIL because no bootstrap-and-intake entrypoint exists yet
```

- [ ] **Step 3: Implement the bootstrap-and-intake entrypoint**

```python
from embedded_ai_toolchain.agent_api.bootstrap_api import run_bootstrap
from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.contracts.bootstrap import BootstrapRequest
from embedded_ai_toolchain.contracts.intake import IntakeRequest


def run_bootstrap_and_intake(request: BootstrapRequest) -> dict[str, object]:
    bootstrap = run_bootstrap(request)
    target_root = bootstrap.variant_path or request.project_root
    intake = run_intake(
        IntakeRequest(
            project_name=target_root.name,
            project_root=target_root,
            chip_name=bootstrap.detection.chip_name or "UNKNOWN",
            package=bootstrap.detection.package or "UNKNOWN",
            flash_kb=0,
            ram_kb=0,
            debug_interface="swd",
            clock_source=bootstrap.detection.clock_source or "unknown",
            pin_map={},
            toolchain_name=bootstrap.backend_match.build_backend or "unknown",
            verification_mode="serial+tcp",
            governance_mode="checkpoint",
            auto_repair_scope=["build_config"],
            unknowns=[],
            baseline_path=None,
        )
    )
    return {"bootstrap": bootstrap, "intake": intake}
```

- [ ] **Step 4: Re-run the bootstrap-and-intake test**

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

- bootstrap output now feeds Phase 0 intake
- a user can call a single entrypoint to detect a project and obtain a governed intake result

## Task 7: Update user-facing docs and regressions

**Files:**
- Modify: `F:\AI-tool\README.md`
- Modify: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md`
- Modify: `F:\AI-tool\tests\test_support_boundary_contract.py`

- [ ] **Step 1: Write the failing support-boundary doc test**

```python
from pathlib import Path


def test_readme_and_intake_skill_document_bootstrap_and_acceptance_variant() -> None:
    readme = Path("F:/AI-tool/README.md").read_text(encoding="utf-8")
    intake_skill = Path("F:/AI-tool/plugins/embedded-ai-toolchain/skills/embedded-intake/SKILL.md").read_text(encoding="utf-8")

    assert "bootstrap" in readme.lower()
    assert "acceptance variant" in readme.lower()
    assert "bootstrap" in intake_skill.lower()
```

- [ ] **Step 2: Run the doc test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_boundary_contract.py -v
```

Expected:

```text
FAIL because bootstrap and acceptance-variant language is not documented yet
```

- [ ] **Step 3: Update docs and skill guidance**

```markdown
## Bootstrap

The toolchain can now detect supported STM32CubeMX project families and generate a managed acceptance variant when a source project is not directly ready for the governed loop.

- source projects remain read-only by default
- acceptance variants live under `.embedded_ai/variants/`
- Phase 0 remains the hard gate after bootstrap
```

```markdown
Use `run_bootstrap_tool` or `run_bootstrap_and_intake_tool` when the user has an existing STM32CubeMX project or needs a managed acceptance variant before Phase 0.
```

- [ ] **Step 4: Re-run the doc and callable regression tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_boundary_contract.py F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py F:\AI-tool\tests\test_tool_entrypoints.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Record a checkpoint**

Record:

- README and intake skill now explain bootstrap and acceptance-variant behavior
- support-boundary and callable-surface tests pass

## Task 8: Full regression and STM32F103 example validation

**Files:**
- Verify only: existing repository

- [ ] **Step 1: Run the focused bootstrap regression suite**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_bootstrap_contracts.py F:\AI-tool\tests\test_bootstrap_detector.py F:\AI-tool\tests\test_bootstrap_classifier.py F:\AI-tool\tests\test_backend_matcher.py F:\AI-tool\tests\test_acceptance_variant_generator.py F:\AI-tool\tests\test_bootstrap_tool_entrypoints.py -v
```

Expected:

```text
All bootstrap tests pass
```

- [ ] **Step 2: Run the full test suite**

Run:

```powershell
python -m pytest F:\AI-tool\tests -v
```

Expected:

```text
All repository tests pass with no callable-surface regressions
```

- [ ] **Step 3: Validate against the STM32F103 example project**

Run:

```powershell
python -c "from embedded_ai_toolchain.tool_entrypoints import run_bootstrap_tool; import json; print(json.dumps(run_bootstrap_tool({'project_root': r'F:\\qianrushi\\xiangmu\\AI-testproject'}), ensure_ascii=False, indent=2))"
```

Expected:

```text
classification is `needs_acceptance_variant`
project_family is `cubemx_keil`
chip_name is `STM32F103RC`
variant_path is populated
```

- [ ] **Step 4: Run the CLI doctor smoke check**

Run:

```powershell
python -m embedded_ai_toolchain.cli doctor
```

Expected:

```text
embedded-ai-toolchain doctor: ok
```

- [ ] **Step 5: Record the release checkpoint**

Record:

- bootstrap lane is callable
- acceptance-variant generation works
- the STM32F103 Keil example is recognized and converted into a managed bootstrap result
- the full regression suite remains green
