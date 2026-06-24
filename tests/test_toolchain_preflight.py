from embedded_ai_toolchain.adapters.real.preflight import ToolchainPreflight


def test_toolchain_preflight_reports_missing_make() -> None:
    preflight = ToolchainPreflight()
    ok, errors = preflight.evaluate(flash_backend="openocd")

    assert ok is False
    assert any("make" in e for e in errors)


def test_toolchain_preflight_reports_missing_jlink() -> None:
    preflight = ToolchainPreflight()
    ok, errors = preflight.evaluate(flash_backend="jlink")

    assert ok is False
    assert any("JLink" in e for e in errors)


def test_toolchain_preflight_accepts_custom_jlink_path(tmp_path) -> None:
    fake_jlink = tmp_path / "JLink.exe"
    fake_jlink.write_text("fake")
    preflight = ToolchainPreflight()
    ok, errors = preflight.evaluate(
        flash_backend="jlink",
        jlink_executable=str(fake_jlink),
    )

    jlink_errors = [e for e in errors if "JLink" in e]
    assert len(jlink_errors) == 0


def test_toolchain_preflight_accepts_custom_make_path(tmp_path) -> None:
    fake_make = tmp_path / "make.exe"
    fake_make.write_text("fake")
    preflight = ToolchainPreflight()
    ok, errors = preflight.evaluate(
        flash_backend="openocd",
        make_executable=str(fake_make),
        check_flash=False,
    )

    make_errors = [e for e in errors if "make" in e.lower()]
    assert len(make_errors) == 0


def test_toolchain_preflight_reports_missing_firmware(tmp_path) -> None:
    preflight = ToolchainPreflight()
    ok, errors = preflight.evaluate(
        flash_backend="jlink",
        firmware_elf=str(tmp_path / "nonexistent.elf"),
    )

    assert any("firmware not found" in e for e in errors)


def test_toolchain_preflight_reports_missing_stlink() -> None:
    preflight = ToolchainPreflight()
    ok, errors = preflight.evaluate(flash_backend="stlink")

    assert ok is False
    assert any("st-flash" in e for e in errors)
