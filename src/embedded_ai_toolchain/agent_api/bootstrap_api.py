from embedded_ai_toolchain.bootstrap.service import BootstrapService
from embedded_ai_toolchain.contracts.bootstrap import BootstrapRequest, BootstrapResponse


def run_bootstrap(request: BootstrapRequest) -> BootstrapResponse:
    return BootstrapService().run(request)
