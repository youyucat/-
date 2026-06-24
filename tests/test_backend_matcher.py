from embedded_ai_toolchain.bootstrap.backend_matcher import BackendMatcher
from embedded_ai_toolchain.contracts.bootstrap import BootstrapDetectionResult


def test_backend_matcher_maps_keil_project_to_openocd() -> None:
    result = BackendMatcher().match(
        BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["openocd", "jlink"],
            uart_candidate="usart1",
        )
    )

    assert result.selected_backend == "keil_openocd"
    assert result.flash_backend == "openocd"
    assert result.supported is True
