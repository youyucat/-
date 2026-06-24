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


def test_project_classifier_marks_empty_root_as_bootstrap_project_creation() -> None:
    result = ProjectClassifier().classify(
        BootstrapDetectionResult(
            project_family="unknown",
            discovered_files=[],
        )
    )

    assert result.classification == "no_project_detected"
    assert result.bootstrap_unknowns == []
