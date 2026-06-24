from embedded_ai_toolchain.contracts.change_contract_api import ChangeContractRequest, ChangeContractResponse
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def run_change_contract(request: ChangeContractRequest) -> ChangeContractResponse:
    artifact_path = None
    if request.project_root is not None:
        artifact_path = GovernanceWorkspace(request.project_root).write_change_contract(request)
    return ChangeContractResponse(**request.model_dump(), artifact_path=artifact_path)
