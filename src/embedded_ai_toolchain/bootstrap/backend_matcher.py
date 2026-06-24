from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


class BackendMatcher:
    def match(self, detection: BootstrapDetectionResult) -> BootstrapBackendMatch:
        if detection.project_family == "cubemx_keil" and "openocd" in detection.flash_backend_candidates:
            return BootstrapBackendMatch(
                selected_backend="keil_openocd",
                build_backend="keil-mdk",
                flash_backend="openocd",
                supported=True,
                reasons=[],
            )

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
