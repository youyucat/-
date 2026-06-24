from embedded_ai_toolchain.contracts.change_contract import ChangeContract
from embedded_ai_toolchain.contracts.generation import GenerationRecord


class GenerationService:
    _DEFAULT_FORBIDDEN_TARGETS = [
        "Drivers/**",
        "Middlewares/**",
        "Core/Src/syscalls.c",
        "Core/Src/sysmem.c",
    ]
    _DEFAULT_WORKFLOW_ARTIFACTS = [
        ".embedded_ai/context/",
        ".embedded_ai/contracts/",
        ".embedded_ai/workflow/",
        ".embedded_ai/reports/",
    ]

    @staticmethod
    def _as_contract_dict(change_contract: ChangeContract | dict[str, object] | None) -> dict[str, object]:
        if isinstance(change_contract, ChangeContract):
            return change_contract.model_dump()
        if isinstance(change_contract, dict):
            return dict(change_contract)
        return {}

    @staticmethod
    def _string(value: object | None, default: str = "unknown") -> str:
        if value is None:
            return default
        text = str(value).strip()
        return text or default

    @staticmethod
    def _vendor_edits_allowed(constraints: list[str]) -> bool:
        normalized = " ".join(item.lower() for item in constraints)
        return (
            "allow vendor" in normalized
            or "vendor edits allowed" in normalized
            or "vendor modification allowed" in normalized
        )

    @staticmethod
    def _execution_model_label(value: str) -> str:
        normalized = value.lower()
        if normalized in {"freertos", "rtos", "threadx", "ucos"}:
            return "rtos-layered"
        if normalized in {"baremetal", "superloop", "no_os"}:
            return "baremetal-layered"
        return "generic-layered"

    @staticmethod
    def _file_role(path: str) -> str:
        normalized = path.replace("\\", "/")
        if normalized.startswith("App/"):
            return "application"
        if normalized.startswith("Core/Src/") or normalized.startswith("Core/Inc/"):
            return "platform-glue"
        if normalized.startswith("BSP/") or normalized.startswith("bsp/"):
            return "board-support"
        if normalized.startswith("Drivers/") or normalized.startswith("Middlewares/"):
            return "vendor"
        return "module"

    def _architecture_profile(
        self,
        *,
        inputs: dict[str, object],
        allowed_files: list[str],
        constraints: list[str],
    ) -> dict[str, object]:
        execution_model = self._string(
            inputs.get("execution_model") or inputs.get("runtime_model") or inputs.get("os"),
            default="unknown",
        )
        architecture = self._string(inputs.get("architecture"), default="arm")
        chip_vendor = self._string(inputs.get("chip_vendor") or inputs.get("vendor"))
        chip_family = self._string(inputs.get("chip_family") or inputs.get("mcu_family"))
        chip_model = self._string(inputs.get("chip_model") or inputs.get("mcu_model"))
        layer_model = self._execution_model_label(execution_model)
        file_roles = {path: self._file_role(path) for path in allowed_files}
        return {
            "architecture": architecture,
            "chip_vendor": chip_vendor,
            "platform_family": chip_family,
            "chip_model": chip_model,
            "execution_model": execution_model,
            "layer_model": layer_model,
            "file_roles": file_roles,
            "permitted_dependency_flow": [
                "application -> service",
                "service -> bsp",
                "bsp -> hal_adapter",
                "hal_adapter -> vendor_hal",
            ],
            "forbidden_dependency_edges": [
                "application -> vendor_hal",
                "application -> generated_code",
                "isr -> business_logic",
            ],
            "contract_constraints": constraints,
        }

    def _coding_rules(
        self,
        *,
        layer_model: str,
        vendor_edits_allowed: bool,
    ) -> list[str]:
        rules = [
            "Do not modify files outside the current allowed_files batch scope.",
            "Keep application logic out of vendor HAL, CubeMX generated code, and middleware trees.",
            "Preserve downward-only dependency flow across application, service, BSP, and HAL adapter layers.",
            "Keep ISR code minimal: capture state, signal work, return quickly.",
            "Do not introduce dynamic allocation unless the active change contract explicitly allows it.",
            "Every changed file must map to a declared change_intent_by_file entry.",
            "Do not widen the batch scope to solve architecture problems; stop and request a new contract.",
        ]
        if not vendor_edits_allowed:
            rules.append("Vendor and generated sources remain read-only unless the contract explicitly allows them.")
        if layer_model == "rtos-layered":
            rules.append("RTOS work must execute in tasks/services, not by moving business logic into ISR or HAL callbacks.")
        if layer_model == "baremetal-layered":
            rules.append("Baremetal work must preserve deterministic superloop timing and avoid hidden background scheduling.")
        return rules

    def _forbidden_targets(self, *, vendor_edits_allowed: bool) -> list[str]:
        if vendor_edits_allowed:
            return ["Middlewares/**"]
        return list(self._DEFAULT_FORBIDDEN_TARGETS)

    def _generation_packet(
        self,
        *,
        feature_goal: str | None,
        batch_goal: str | None,
        allowed_files: list[str],
        acceptance_target: dict[str, object] | None,
        change_intent_by_file: dict[str, str],
        constraints: list[str],
        stop_conditions: list[str],
        architecture_profile: dict[str, object],
        coding_rules: list[str],
        forbidden_targets: list[str],
    ) -> dict[str, object]:
        return {
            "feature_goal": feature_goal,
            "batch_goal": batch_goal,
            "allowed_files": allowed_files,
            "change_intent_by_file": change_intent_by_file,
            "acceptance_target": acceptance_target or {},
            "constraints": constraints,
            "stop_conditions": stop_conditions,
            "architecture_profile": architecture_profile,
            "coding_rules": coding_rules,
            "forbidden_targets": forbidden_targets,
        }

    def _review_packet(self) -> dict[str, object]:
        return {
            "required_checks": [
                "allowed_files_scope",
                "change_intent_mapping",
                "vendor_layer_protection",
                "architecture_dependency_direction",
                "acceptance_binding",
            ],
            "stop_conditions": [
                "missing_governance_packet",
                "file_scope_mismatch",
                "vendor_path_touched_without_contract_permission",
                "missing_change_intent_mapping",
            ],
            "artifact_requirements": [
                ".embedded_ai/contracts/",
                ".embedded_ai/reports/",
            ],
        }

    def generate(
        self,
        *,
        impact_scope: list[str] | None = None,
        dangerous_actions: list[str] | None = None,
        manual_approval_granted: bool = False,
        feature_goal: str | None = None,
        batch_goal: str | None = None,
        allowed_files: list[str] | None = None,
        acceptance_target: dict[str, object] | None = None,
        change_contract: ChangeContract | None = None,
    ) -> GenerationRecord:
        contract = self._as_contract_dict(change_contract)
        if contract:
            feature_goal = str(contract.get("goal")) if contract.get("goal") is not None else feature_goal
            batch_goal = str(contract.get("batch_goal")) if contract.get("batch_goal") is not None else batch_goal
            allowed_files = [str(item) for item in contract.get("allowed_files", [])]
            acceptance_target = dict(contract.get("acceptance_target") or {})
        effective_impact_scope = impact_scope or ["review", "build", "flash", "verify", "diagnose", "repair"]
        allowed_files = allowed_files or []
        constraints = [str(item) for item in contract.get("constraints", [])]
        stop_conditions = [str(item) for item in contract.get("stop_conditions", [])]
        inputs = dict(contract.get("inputs") or {})
        change_intent_by_file = {
            str(path): str(intent)
            for path, intent in dict(contract.get("change_intent_by_file") or {}).items()
        }
        vendor_edits_allowed = self._vendor_edits_allowed(constraints)
        architecture_profile = self._architecture_profile(
            inputs=inputs,
            allowed_files=allowed_files,
            constraints=constraints,
        )
        coding_rules = self._coding_rules(
            layer_model=str(architecture_profile.get("layer_model", "generic-layered")),
            vendor_edits_allowed=vendor_edits_allowed,
        )
        forbidden_targets = self._forbidden_targets(vendor_edits_allowed=vendor_edits_allowed)
        generation_packet = self._generation_packet(
            feature_goal=feature_goal,
            batch_goal=batch_goal,
            allowed_files=allowed_files,
            acceptance_target=acceptance_target,
            change_intent_by_file=change_intent_by_file,
            constraints=constraints,
            stop_conditions=stop_conditions,
            architecture_profile=architecture_profile,
            coding_rules=coding_rules,
            forbidden_targets=forbidden_targets,
        )
        review_packet = self._review_packet()
        return GenerationRecord(
            attempted=True,
            change_intent="governed embedded loop execution",
            assumptions=[
                "phase0 intake already resolved blocking unknowns",
                "loop execution remains bounded by policy and approval gates",
            ],
            impact_scope=effective_impact_scope,
            dangerous_actions=dangerous_actions or [],
            manual_approval_granted=manual_approval_granted,
            requires_review=True,
            requires_governor_clearance=True,
            feature_goal=feature_goal,
            batch_goal=batch_goal,
            allowed_files=allowed_files,
            acceptance_target=acceptance_target,
            architecture_profile=architecture_profile,
            coding_rules=coding_rules,
            generation_packet=generation_packet,
            review_packet=review_packet,
            forbidden_targets=forbidden_targets,
            required_workflow_artifacts=list(self._DEFAULT_WORKFLOW_ARTIFACTS),
        )
