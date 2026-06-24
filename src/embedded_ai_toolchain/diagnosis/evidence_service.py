class DiagnosisEvidenceService:
    def build_summary(
        self,
        timeline: list[dict[str, str | bool]],
        verify_detail: str,
        technical_category: str,
    ) -> str:
        successful_stages = [
            str(item["state"])
            for item in timeline
            if bool(item["ok"]) is True and str(item["state"]) in {"build", "flash", "review"}
        ]
        if successful_stages:
            prior_context = ", ".join(successful_stages)
            return f"{technical_category}: {verify_detail}; prior stages ok: {prior_context}"
        return f"{technical_category}: {verify_detail}"
