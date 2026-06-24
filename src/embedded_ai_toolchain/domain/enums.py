from enum import StrEnum


class Scenario(StrEnum):
    BAREMETAL = "baremetal"
    FREERTOS = "freertos"


class GovernanceMode(StrEnum):
    CHECKPOINT = "checkpoint"
    FULL_AUTO = "full_auto"


class UnknownSeverity(StrEnum):
    BLOCKING = "blocking"
    WARNING = "warning"
    INFORMATIONAL = "informational"


class SupportLevel(StrEnum):
    FORMAL = "formal"
    EXPERIMENTAL = "experimental"
    UNSUPPORTED = "unsupported"
