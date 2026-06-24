from fnmatch import fnmatch

from embedded_ai_toolchain.contracts.review import ReviewRecord


class ReviewService:
    @staticmethod
    def _as_dict(payload: dict[str, object] | object | None) -> dict[str, object]:
        if payload is None:
            return {}
        if hasattr(payload, "model_dump"):
            return payload.model_dump()
        if isinstance(payload, dict):
            return dict(payload)
        return {}

    @staticmethod
    def _matches_forbidden_target(path: str, pattern: str) -> bool:
        normalized_path = path.replace("\\", "/")
        normalized_pattern = pattern.replace("\\", "/")
        if normalized_pattern.endswith("/**"):
            prefix = normalized_pattern[:-3]
            return normalized_path.startswith(prefix)
        return fnmatch(normalized_path, normalized_pattern)

    def review(
        self,
        generated_change: dict[str, object] | None = None,
        change_contract: dict[str, object] | None = None,
        generated_change_record: dict[str, object] | None = None,
    ) -> ReviewRecord:
        generated_change = self._as_dict(generated_change)
        change_contract = self._as_dict(change_contract)
        generated_change_record = self._as_dict(generated_change_record)
        dangerous_actions = [str(action) for action in generated_change.get("dangerous_actions", [])]
        manual_approval_granted = bool(generated_change.get("manual_approval_granted", False))
        impact_scope = [str(scope) for scope in generated_change.get("impact_scope", [])]
        allowed_files = [str(path) for path in generated_change.get("allowed_files", [])]
        contract_allowed_files = [str(path) for path in change_contract.get("allowed_files", [])]
        generation_packet = self._as_dict(generated_change.get("generation_packet"))
        review_packet = self._as_dict(generated_change.get("review_packet"))
        architecture_profile = self._as_dict(generated_change.get("architecture_profile"))
        coding_rules = [str(rule) for rule in generated_change.get("coding_rules", [])]
        forbidden_targets = [str(pattern) for pattern in generated_change.get("forbidden_targets", [])]
        required_workflow_artifacts = [str(path) for path in generated_change.get("required_workflow_artifacts", [])]
        contract_change_intent = {
            str(path): str(intent)
            for path, intent in dict(change_contract.get("change_intent_by_file") or {}).items()
        }
        packet_change_intent = {
            str(path): str(intent)
            for path, intent in dict(generation_packet.get("change_intent_by_file") or {}).items()
        }
        contract_batch_id = str(change_contract.get("batch_id") or "").strip()
        generated_batch_id = str(generated_change_record.get("batch_id") or "").strip()
        recorded_changed_files = [str(path) for path in generated_change_record.get("changed_files", [])]
        observed_changed_files = [str(path) for path in generated_change_record.get("observed_changed_files", [])]
        observed_diff_raw = self._as_dict(generated_change_record.get("observed_diff"))
        observed_diff = {
            "added": [str(path) for path in observed_diff_raw.get("added", [])],
            "modified": [str(path) for path in observed_diff_raw.get("modified", [])],
            "deleted": [str(path) for path in observed_diff_raw.get("deleted", [])],
        }
        observed_diff_entries_raw = generated_change_record.get("observed_diff_entries", [])
        observed_diff_entries = [self._as_dict(item) for item in observed_diff_entries_raw if item is not None]
        patch_hunks_raw = generated_change_record.get("patch_hunks", [])
        patch_hunks = [self._as_dict(item) for item in patch_hunks_raw if item is not None]
        workspace_diff_available = bool(generated_change_record.get("workspace_diff_available", False))
        recorded_change_summary = {
            str(path): str(summary)
            for path, summary in dict(generated_change_record.get("change_summary_by_file") or {}).items()
        }
        governed_batch_context = bool(
            change_contract.get("batch_id")
            or contract_allowed_files
            or contract_change_intent
        )
        must_fix: list[str] = []
        rule_hits: list[str] = []

        if (
            ("modify_oracle_definition" in dangerous_actions or "oracle_definition" in impact_scope)
            and not manual_approval_granted
        ):
            must_fix.append("manual approval required for Oracle changes")
            rule_hits.append("safety.oracle.manual_approval_required")
        if contract_allowed_files and allowed_files != contract_allowed_files:
            must_fix.append("generated file scope does not match change contract")
            rule_hits.append("governance.change_contract.allowed_files_mismatch")
        if governed_batch_context and not all(
            [generation_packet, review_packet, architecture_profile, coding_rules, forbidden_targets, required_workflow_artifacts]
        ):
            must_fix.append("generation output is missing one or more required governance packets")
            rule_hits.append("governance.change_packet.missing")
        if contract_allowed_files and any(path not in packet_change_intent for path in contract_allowed_files):
            must_fix.append("every allowed file must have a change_intent_by_file entry in the generation packet")
            rule_hits.append("governance.change_contract.change_intent_incomplete")
        if contract_change_intent and packet_change_intent and packet_change_intent != contract_change_intent:
            must_fix.append("generation packet change_intent_by_file must exactly match the approved contract")
            rule_hits.append("governance.change_contract.change_intent_mismatch")
        if governed_batch_context and not generated_change_record:
            must_fix.append("generated change record is required before review for a governed code batch")
            rule_hits.append("governance.generated_change_record.missing")
        if generated_change_record and contract_batch_id and generated_batch_id != contract_batch_id:
            must_fix.append("generated change record batch_id must exactly match the approved change contract batch_id")
            rule_hits.append("governance.generated_change_record.batch_id_mismatch")
        if generated_change_record and contract_allowed_files and recorded_changed_files != contract_allowed_files:
            must_fix.append("generated change record changed_files must exactly match the approved contract scope")
            rule_hits.append("governance.generated_change_record.scope_mismatch")
        if generated_change_record and recorded_changed_files and any(
            path not in recorded_change_summary for path in recorded_changed_files
        ):
            must_fix.append("generated change record must include change_summary_by_file coverage for every changed file")
            rule_hits.append("governance.generated_change_record.summary_incomplete")
        observed_diff_union = sorted(observed_diff["added"] + observed_diff["modified"] + observed_diff["deleted"])
        observed_entry_projection = {
            "added": sorted(str(item.get("path")) for item in observed_diff_entries if str(item.get("status")) == "added"),
            "modified": sorted(str(item.get("path")) for item in observed_diff_entries if str(item.get("status")) == "modified"),
            "deleted": sorted(str(item.get("path")) for item in observed_diff_entries if str(item.get("status")) == "deleted"),
        }
        patch_hunk_projection = {
            "added": sorted(str(item.get("path")) for item in patch_hunks if str(item.get("status")) == "added"),
            "modified": sorted(str(item.get("path")) for item in patch_hunks if str(item.get("status")) == "modified"),
            "deleted": sorted(str(item.get("path")) for item in patch_hunks if str(item.get("status")) == "deleted"),
        }
        if workspace_diff_available and observed_diff_union and sorted(observed_changed_files) != observed_diff_union:
            must_fix.append("generated change record observed_changed_files must match the detailed observed_diff union")
            rule_hits.append("governance.workspace_diff.detail_mismatch")
        if workspace_diff_available and observed_diff_entries and observed_entry_projection != {
            "added": sorted(observed_diff["added"]),
            "modified": sorted(observed_diff["modified"]),
            "deleted": sorted(observed_diff["deleted"]),
        }:
            must_fix.append("generated change record observed_diff_entries must exactly match observed_diff status groupings")
            rule_hits.append("governance.workspace_diff.entries_mismatch")
        if workspace_diff_available and patch_hunks and patch_hunk_projection != {
            "added": sorted(observed_diff["added"]),
            "modified": sorted(observed_diff["modified"]),
            "deleted": sorted(observed_diff["deleted"]),
        }:
            must_fix.append("generated change record patch_hunks must exactly match observed_diff status groupings")
            rule_hits.append("governance.patch_hunks.mismatch")
        if workspace_diff_available and sorted(observed_changed_files) != sorted(recorded_changed_files):
            must_fix.append("generated change record changed_files must exactly match the actual workspace diff")
            rule_hits.append("governance.workspace_diff.mismatch")
        if forbidden_targets:
            touched_forbidden = [
                path
                for path in allowed_files
                if any(self._matches_forbidden_target(path, pattern) for pattern in forbidden_targets)
            ]
            if touched_forbidden:
                must_fix.append("vendor or forbidden targets were included in the batch scope")
                rule_hits.append("governance.forbidden_targets.vendor_path")

        return ReviewRecord(
            attempted=True,
            passed=not rule_hits,
            risk_level="high" if rule_hits else "low",
            must_fix=must_fix,
            rule_hits=rule_hits,
        )
