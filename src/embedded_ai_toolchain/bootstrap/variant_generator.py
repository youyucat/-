from pathlib import Path
import json

from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


class AcceptanceVariantGenerator:
    def generate(
        self,
        *,
        project_root: Path,
        detection: BootstrapDetectionResult,
        backend_match: BootstrapBackendMatch,
    ) -> Path:
        raw_name = (detection.chip_name or "stm32").lower()
        safe_name = raw_name.replace("(", "").replace(")", "").replace(" ", "_")
        variant_root = (
            project_root
            / ".embedded_ai"
            / "variants"
            / f"{safe_name}_acceptance_v1"
        )
        bootstrap_mode = "derive_from_detected_project"
        manifest_project_family = detection.project_family
        if detection.project_family == "unknown" and not detection.discovered_files:
            bootstrap_mode = "create_from_empty_root"
            manifest_project_family = "bootstrap_generated"

        for relative in ("source_snapshot", "project/Core/Src", "project/linker", "contracts", "artifacts", "manifests", "openocd"):
            (variant_root / relative).mkdir(parents=True, exist_ok=True)

        (variant_root / "project" / "Makefile").write_text(
            """SHELL := cmd.exe
PROJECT_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
ARTIFACT := $(PROJECT_DIR)/../artifacts/acceptance.elf
MAIN_SRC := $(PROJECT_DIR)/Core/Src/main.c
STARTUP_SRC := $(PROJECT_DIR)/Core/Src/startup_stub.c
LINKER_SCRIPT := $(PROJECT_DIR)/linker/acceptance.ld
CC := arm-none-eabi-gcc
CFLAGS := -mcpu=cortex-m3 -mthumb -ffreestanding -nostdlib -Os -Wall -Wextra
LDFLAGS := -T $(LINKER_SCRIPT) -Wl,--gc-sections -Wl,--entry=acceptance_reset_handler

all: $(ARTIFACT)

$(ARTIFACT): $(MAIN_SRC) $(STARTUP_SRC) $(LINKER_SCRIPT)
\t@if not exist "$(PROJECT_DIR)/../artifacts" mkdir "$(PROJECT_DIR)/../artifacts"
\t$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(MAIN_SRC) $(STARTUP_SRC)

clean:
\t-del /Q $(ARTIFACT) 2>NUL

emit-artifact: $(ARTIFACT)
""",
            encoding="utf-8",
        )

        (variant_root / "project" / "Core" / "Src" / "main.c").write_text(
            """#define RCC_APB2ENR (*(volatile unsigned int *)0x40021018u)
#define GPIOA_CRH  (*(volatile unsigned int *)0x40010804u)
#define USART1_SR  (*(volatile unsigned int *)0x40013800u)
#define USART1_DR  (*(volatile unsigned int *)0x40013804u)
#define USART1_BRR (*(volatile unsigned int *)0x40013808u)
#define USART1_CR1 (*(volatile unsigned int *)0x4001380Cu)

static void delay(volatile unsigned int cycles) {
    while (cycles--) {
        __asm__ volatile("nop");
    }
}

static void uart1_init(void) {
    RCC_APB2ENR |= (1u << 2) | (1u << 14);

    GPIOA_CRH &= ~((0xFu << 4) | (0xFu << 8));
    GPIOA_CRH |= (0xBu << 4) | (0x4u << 8);

    USART1_BRR = 0x0045u;
    USART1_CR1 = (1u << 13) | (1u << 3);
}

static void uart1_write_char(char value) {
    while ((USART1_SR & (1u << 7)) == 0u) {
    }
    USART1_DR = (unsigned int)value;
}

static void uart1_write_str(const char *text) {
    while (*text != '\\0') {
        uart1_write_char(*text++);
    }
}

int main(void) {
    uart1_init();
    uart1_write_str("BOOT:OK\\r\\n");
    while (1) {
        uart1_write_str("HEARTBEAT:OK\\r\\n");
        delay(800000u);
    }
    return 0;
}
""",
            encoding="utf-8",
        )

        (variant_root / "project" / "Core" / "Src" / "startup_stub.c").write_text(
            """extern int main(void);

void acceptance_reset_handler(void) {
    main();
}

__attribute__((section(".isr_vector")))
void (*const vector_table[])(void) = {
    (void (*)(void))0x2000C000,
    acceptance_reset_handler,
};
""",
            encoding="utf-8",
        )

        (variant_root / "project" / "linker" / "acceptance.ld").write_text(
            """MEMORY
{
  FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 256K
  RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 48K
}

SECTIONS
{
  .isr_vector : {
    KEEP(*(.isr_vector))
  } > FLASH

  .text : {
    *(.text*)
    *(.rodata*)
  } > FLASH

  .data : {
    *(.data*)
  } > RAM AT > FLASH

  .bss : {
    *(.bss*)
  } > RAM
}
""",
            encoding="utf-8",
        )

        (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
            json.dumps(
                {
                    "verification_mode": "serial+tcp",
                    "required_frames": ["BOOT:OK", "HEARTBEAT:OK"],
                    "serial_expect": "BOOT:OK",
                    "tcp_expect": "HEARTBEAT:OK",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        (variant_root / "openocd" / "acceptance.cfg").write_text(
            """source [find interface/stlink.cfg]
source [find target/stm32f1x.cfg]
reset_config srst_only
""",
            encoding="utf-8",
        )

        (variant_root / "manifests" / "execution_plan.json").write_text(
            json.dumps(
                {
                    "makefile": "project/Makefile",
                    "firmware_elf": "artifacts/acceptance.elf",
                    "board_cfg": "openocd/acceptance.cfg" if backend_match.flash_backend == "openocd" else None,
                    "serial_port": None,
                    "serial_baudrate": 115200,
                    "serial_expect": "BOOT:OK",
                    "tcp_host": "127.0.0.1",
                    "tcp_port": 9000,
                    "tcp_expect": "HEARTBEAT:OK",
                    "verification_mode": "serial+tcp",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        (variant_root / "manifests" / "variant_manifest.json").write_text(
            json.dumps(
                {
                    "source_project": str(project_root),
                    "project_family": manifest_project_family,
                    "chip_name": detection.chip_name,
                    "chip_part_number": detection.chip_part_number,
                    "backend": backend_match.selected_backend,
                    "mutation_policy": "read_only_source",
                    "bootstrap_mode": bootstrap_mode,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        return variant_root
