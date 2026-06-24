from embedded_ai_toolchain.contracts.runtime_agents import RuntimeAgentRecord, SupervisionChainRecord


class RuntimeAgentProjector:
    _role_map = {
        "review": "reviewer",
        "build": "builder",
        "flash": "flasher",
        "verify": "verifier",
        "diagnose": "diagnosis",
        "repair": "repair",
    }

    def project_runtime_agents(
        self,
        timeline: list[dict[str, str | bool]],
        diagnosis_detail: str | None = None,
    ) -> list[RuntimeAgentRecord]:
        agents: list[RuntimeAgentRecord] = []
        for item in timeline:
            state = str(item["state"])
            if state not in self._role_map:
                continue
            agents.append(
                RuntimeAgentRecord(
                    role=self._role_map[state],
                    decision=str(item["detail"]),
                )
            )

        if diagnosis_detail:
            agents.append(RuntimeAgentRecord(role="diagnosis", decision=diagnosis_detail))
        return agents

    def project_supervision_chain(
        self,
        timeline: list[dict[str, str | bool]],
        diagnosis_detail: str | None = None,
        include_author: bool = True,
    ) -> SupervisionChainRecord:
        sequence: list[str] = []
        if include_author:
            sequence.append("author")

        sequence.extend(["reviewer", "builder", "flasher", "verifier"])
        if diagnosis_detail:
            sequence.append("diagnosis")
        if any(str(item["state"]) == "repair" for item in timeline):
            sequence.extend(["repair", "reviewer"])
        return SupervisionChainRecord(sequence=sequence)
