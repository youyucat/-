from pathlib import Path

from embedded_ai_toolchain.bootstrap.detector import ProjectDetector


def test_project_detector_identifies_cubemx_keil_project(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text(
        "Mcu.Name=STM32F103RC\nMcu.Package=LQFP64\nPA9.GPIO_Label=USART1_TX\nRCC.HSE_VALUE=8000000\n",
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F103RC</Device>
<OutputDirectory>demo\\</OutputDirectory>
<OutputName>demo</OutputName>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_family == "cubemx_keil"
    assert result.chip_name == "STM32F103RC"
    assert result.project_device == "STM32F103RC"
    assert result.build_backend == "keil-mdk"
    assert result.conflict_keys == []
    assert result.flash_backend_candidates == ["openocd", "jlink"]


def test_project_detector_identifies_freertos_scenario_and_f411_memory(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F411R(C-E)Tx",
                "Mcu.CPN=STM32F411RET6",
                "Mcu.Package=LQFP64",
                "Mcu.IP0=FREERTOS",
                "PA9.Signal=USART1_TX",
                "RCC.HSE_VALUE=25000000",
            ]
        ),
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_family == "cubemx_keil"
    assert result.scenario == "freertos"
    assert result.flash_kb == 512
    assert result.ram_kb == 128
