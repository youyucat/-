from embedded_ai_toolchain.runtime.manifest_service import ManifestService


def test_manifest_service_detects_toolchain_drift() -> None:
    service = ManifestService()

    original = service.fingerprint({"gcc_version": "13.2.1", "openocd_version": "0.12.0"})
    drifted = service.fingerprint({"gcc_version": "14.0.0", "openocd_version": "0.12.0"})

    assert original != drifted
