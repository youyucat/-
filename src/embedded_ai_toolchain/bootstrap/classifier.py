from embedded_ai_toolchain.contracts.bootstrap import BootstrapDetectionResult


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
