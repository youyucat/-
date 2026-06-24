from embedded_ai_toolchain.contracts.feature_intake import FeatureIntakeRequest, FeatureIntakeResponse, InputBinding
from embedded_ai_toolchain.domain.enums import UnknownSeverity
from embedded_ai_toolchain.domain.models import UnknownItem


class FeatureIntakeService:
    def evaluate(self, request: FeatureIntakeRequest) -> FeatureIntakeResponse:
        unknowns = self._blocking_unknowns(request)
        blocking_keys = [item.key for item in unknowns]
        return FeatureIntakeResponse(
            can_proceed=not blocking_keys,
            blocking_unknown_keys=blocking_keys,
            next_action="proceed_to_contract" if not blocking_keys else "resolve_unknowns",
            unknowns=unknowns,
            confirmed_facts=self._confirmed_facts(request),
        )

    def _blocking_unknowns(self, request: FeatureIntakeRequest) -> list[UnknownItem]:
        unknowns: list[UnknownItem] = []
        if request.feature_type == "display_game":
            unknowns.extend(self._require_display_game_fields(request))
        elif request.feature_type == "lcd_text":
            unknowns.extend(self._require_lcd_text_fields(request))
        elif request.feature_type == "uart_command":
            unknowns.extend(self._require_uart_command_fields(request))
        else:
            unknowns.append(self._unknown("feature_type_supported", "Confirm a supported embedded feature type."))

        if request.acceptance_mode in {None, ""}:
            unknowns.append(self._unknown("acceptance_mode", "Confirm how this feature will be accepted."))
        elif request.acceptance_mode == "serial_pattern":
            if request.serial_port in {None, ""}:
                unknowns.append(self._unknown("serial_port", "Confirm the serial port used for acceptance."))
            if request.serial_expect in {None, ""}:
                unknowns.append(self._unknown("serial_expect", "Confirm the structured serial marker used for automatic acceptance."))
        elif request.acceptance_mode == "serial_request_response":
            if request.serial_port in {None, ""}:
                unknowns.append(self._unknown("serial_port", "Confirm the serial port used for acceptance."))
            if request.serial_request in {None, ""}:
                unknowns.append(self._unknown("serial_request", "Confirm the structured serial request used for automatic acceptance."))
            if request.serial_expect in {None, ""}:
                unknowns.append(self._unknown("serial_expect", "Confirm the structured serial response marker used for automatic acceptance."))
        return unknowns

    def _require_display_game_fields(self, request: FeatureIntakeRequest) -> list[UnknownItem]:
        unknowns: list[UnknownItem] = []
        if request.display_controller in {None, ""}:
            unknowns.append(self._unknown("display_controller", "Confirm the OLED controller model."))
        if request.display_bus in {None, ""}:
            unknowns.append(self._unknown("display_bus", "Confirm whether the display uses I2C or SPI."))
        if request.display_resolution in {None, ""}:
            unknowns.append(self._unknown("display_resolution", "Confirm the display resolution."))
        if request.display_bus == "i2c":
            for key in ("scl", "sda"):
                if key not in request.display_pins or not request.display_pins[key]:
                    unknowns.append(self._unknown("display_pins", "Confirm I2C OLED pin mappings for SCL and SDA."))
                    break
        elif request.display_bus == "spi":
            required = ("sck", "mosi", "cs", "dc", "res")
            for key in required:
                if key not in request.display_pins or not request.display_pins[key]:
                    unknowns.append(self._unknown("display_pins", "Confirm SPI OLED pin mappings including CS, DC, and RES."))
                    break
        elif not request.display_pins:
            unknowns.append(self._unknown("display_pins", "Confirm display pin mappings."))
        jump_binding = self._jump_binding(request)
        if jump_binding is None or not jump_binding.pins or not jump_binding.mode or not jump_binding.active_level:
            unknowns.append(self._unknown("jump_input", "Confirm which input pin triggers the jump action."))
        if request.acceptance_mode in {"lcd_manual_observation", "manual_observation"}:
            unknowns.append(
                self._unknown(
                    "machine_observable_acceptance",
                    "Display-game acceptance must be machine observable. Expose structured serial telemetry instead of manual observation.",
                )
            )
        return unknowns

    def _require_lcd_text_fields(self, request: FeatureIntakeRequest) -> list[UnknownItem]:
        unknowns: list[UnknownItem] = []
        if request.display_controller in {None, ""}:
            unknowns.append(self._unknown("display_controller", "Confirm the display controller model."))
        if request.display_bus in {None, ""}:
            unknowns.append(self._unknown("display_bus", "Confirm whether the display uses I2C or SPI."))
        if request.display_resolution in {None, ""}:
            unknowns.append(self._unknown("display_resolution", "Confirm the display resolution."))
        if not request.display_pins:
            unknowns.append(self._unknown("display_pins", "Confirm display pin mappings."))
        return unknowns

    def _require_uart_command_fields(self, request: FeatureIntakeRequest) -> list[UnknownItem]:
        unknowns: list[UnknownItem] = []
        if request.serial_port in {None, ""}:
            unknowns.append(self._unknown("serial_port", "Confirm the serial port used by the UART command path."))
        return unknowns

    def _confirmed_facts(self, request: FeatureIntakeRequest) -> dict[str, object]:
        jump_binding = self._jump_binding(request)
        input_bindings = {
            key: value.model_dump() for key, value in request.input_bindings.items()
        }
        if "jump" not in input_bindings and jump_binding is not None:
            input_bindings["jump"] = jump_binding.model_dump()
        suggested_acceptance_target: dict[str, object] | None = None
        if request.acceptance_mode == "serial_pattern" and request.serial_expect not in {None, ""}:
            suggested_acceptance_target = {
                "type": "serial_pattern",
                "expect": request.serial_expect,
            }
        elif (
            request.acceptance_mode == "serial_request_response"
            and request.serial_request not in {None, ""}
            and request.serial_expect not in {None, ""}
        ):
            suggested_acceptance_target = {
                "type": "serial_request_response",
                "request": request.serial_request,
                "expect": request.serial_expect,
            }
        return {
            "project_root": str(request.project_root),
            "feature_goal": request.feature_goal,
            "feature_type": request.feature_type,
            "acceptance_mode": request.acceptance_mode,
            "display_controller": request.display_controller,
            "display_bus": request.display_bus,
            "display_resolution": request.display_resolution,
            "display_pins": dict(request.display_pins),
            "input_bindings": input_bindings,
            "input_keys": dict(request.input_keys),
            "serial_port": request.serial_port,
            "serial_request": request.serial_request,
            "serial_expect": request.serial_expect,
            "suggested_acceptance_target": suggested_acceptance_target,
        }

    @staticmethod
    def _jump_binding(request: FeatureIntakeRequest):
        binding = request.input_bindings.get("jump")
        if binding is not None:
            return binding
        legacy_jump = request.input_keys.get("jump")
        if legacy_jump in {None, ""}:
            return None
        return InputBinding(mode="single", pins=[legacy_jump], active_level="low")

    @staticmethod
    def _unknown(key: str, question: str) -> UnknownItem:
        return UnknownItem(
            schema_version="1.0",
            key=key,
            severity=UnknownSeverity.BLOCKING,
            question=question,
        )
