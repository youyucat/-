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
