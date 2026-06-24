class RecoveryService:
    @staticmethod
    def _recovery(
        incident: str,
        action: str,
        detail: str,
        *,
        requires_approval: bool = False,
        user_action_required: bool = False,
        intervention_type: str | None = None,
    ) -> dict[str, object]:
        return {
            "incident": incident,
            "action": action,
            "requires_approval": requires_approval,
            "user_action_required": user_action_required,
            "intervention_type": intervention_type,
            "detail": detail,
        }

    def infer_incident(
        self,
        final_state: str,
        diagnosis_category: str | None,
        technical_category: str | None = None,
        failure_state: str | None = None,
        error_summary: dict[str, object] | None = None,
    ) -> str:
        error_text = " ".join(
            str((error_summary or {}).get(key, ""))
            for key in ("detail", "stderr", "stdout")
        ).lower()
        if final_state == "diagnose" and technical_category == "serial_port_busy":
            return "serial_port_busy"
        if final_state == "diagnose" and technical_category == "serial_no_data":
            return "serial_no_data"
        if final_state == "diagnose" and technical_category == "serial_output_absent":
            return "serial_output_absent"
        if final_state == "diagnose" and technical_category == "serial_pattern_mismatch":
            return "serial_pattern_mismatch"
        if final_state == "diagnose" and technical_category == "serial_read_error":
            return "serial_read_error"
        if final_state == "diagnose" and technical_category == "tcp_verification":
            return "tcp_verification"
        if final_state == "diagnose" and technical_category == "verification_script":
            return "verification_script"
        if final_state == "diagnose" and diagnosis_category == "verification":
            return "verify_blocked"
        if final_state == "failed" and failure_state == "flash":
            if any(
                marker in error_text
                for marker in (
                    "target not halted",
                    "unable to connect",
                    "cannot connect",
                    "no device",
                    "init mode failed",
                    "jtag status contains invalid mode",
                    "timed out while waiting for target halted",
                    "error connecting dp",
                )
            ):
                return "flash_link_error"
        if final_state == "repair":
            return "repair_failed"
        return "generic_retry"

    def plan(self, incident: str) -> dict[str, object]:
        if incident == "openocd_hung_target":
            return self._recovery(
                incident,
                "request_manual_power_cycle",
                "target appears hung; manual power cycle required",
                user_action_required=True,
                intervention_type="external_hardware",
            )
        if incident == "verify_blocked":
            return self._recovery(
                incident,
                "inspect_verification_path",
                "verification failed and automatic repair could not continue",
            )
        if incident == "serial_port_busy":
            return self._recovery(
                incident,
                "fix_serial_port_conflict_and_rerun",
                "serial port is busy; close the conflicting holder and rerun verification",
                user_action_required=True,
                intervention_type="external_hardware",
            )
        if incident == "serial_no_data":
            return self._recovery(
                incident,
                "inspect_runtime_output_path",
                "serial verification saw no runtime output; inspect firmware runtime path and UART bring-up",
            )
        if incident == "serial_output_absent":
            return self._recovery(
                incident,
                "check_board_power_and_uart_output_then_rerun",
                "serial verification saw no output across repeated attempts; inspect board power, reset state, UART wiring, and terminal path before rerun",
                user_action_required=True,
                intervention_type="external_hardware",
            )
        if incident == "serial_pattern_mismatch":
            return self._recovery(
                incident,
                "review_verification_contract",
                "serial output did not match expected pattern; review acceptance contract and emitted logs",
            )
        if incident == "serial_read_error":
            return self._recovery(
                incident,
                "fix_serial_link_and_rerun",
                "serial read failed; inspect cable, port stability, and adapter settings before rerun",
                user_action_required=True,
                intervention_type="external_hardware",
            )
        if incident == "tcp_verification":
            return self._recovery(
                incident,
                "rebuild_tcp_verify_path",
                "tcp-side verification failed; inspect host verifier path and socket contract",
            )
        if incident == "verification_script":
            return self._recovery(
                incident,
                "inspect_verification_script",
                "verification script failed; inspect verifier script and runtime dependencies",
            )
        if incident == "flash_link_error":
            return self._recovery(
                incident,
                "fix_flash_link_and_rerun",
                "flash stage could not reach the target; inspect debug probe, wiring, power, reset state, and flash backend settings",
                user_action_required=True,
                intervention_type="external_hardware",
            )
        if incident == "repair_failed":
            return self._recovery(
                incident,
                "review_repair_patch",
                "repair attempt failed and requires manual review",
            )
        return self._recovery(
            incident,
            "retry_connection",
            "safe automatic retry",
        )
