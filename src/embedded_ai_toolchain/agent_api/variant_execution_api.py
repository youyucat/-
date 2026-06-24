from embedded_ai_toolchain.bootstrap.variant_execution_service import VariantExecutionPlanner
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionPlanResponse, VariantExecutionRequest


def plan_variant_execution(request: VariantExecutionRequest) -> VariantExecutionPlanResponse:
    return VariantExecutionPlanner().plan(request)
