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
            flash_backend_candidates=["openocd", "jlink"],
            uart_candidate="usart1",
            discovered_files=["AI-testproject.ioc", "MDK-ARM/AI-testproject.uvprojx"],
        ),
        classification="needs_acceptance_variant",
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_openocd",
            build_backend="keil-mdk",
            flash_backend="openocd",
            supported=True,
            reasons=[],
        ),
        variant_path=tmp_path / ".embedded_ai" / "variants" / "variant-a",
        bootstrap_unknowns=["verification_contract"],
    )

    assert response.classification == "needs_acceptance_variant"
    assert response.backend_match.selected_backend == "keil_openocd"
    assert response.variant_path is not None
