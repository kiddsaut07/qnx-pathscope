from dataclasses import dataclass, field


EVIDENCE_DECLARED = "DECLARED"
EVIDENCE_OBSERVED = "OBSERVED"
EVIDENCE_CORRELATED = "CORRELATED"
EVIDENCE_INFERRED = "INFERRED"
EVIDENCE_UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class Registration:
    path: str
    manager: str = "unknown"
    flags: frozenset[str] = field(default_factory=frozenset)
    pid: int | None = None
    source: str = "declared"
    evidence: str = EVIDENCE_DECLARED
    order: int = 0
    raw: str = ""


@dataclass(frozen=True)
class MountEntry:
    path: str
    pid: int | None = None
    manager: str | None = None
    raw: str = ""
    evidence: str = EVIDENCE_OBSERVED
