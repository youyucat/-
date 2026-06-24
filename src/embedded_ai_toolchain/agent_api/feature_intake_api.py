from embedded_ai_toolchain.contracts.feature_intake import FeatureIntakeRequest, FeatureIntakeResponse
from embedded_ai_toolchain.intake.feature_service import FeatureIntakeService


def run_feature_intake(request: FeatureIntakeRequest) -> FeatureIntakeResponse:
    return FeatureIntakeService().evaluate(request)
