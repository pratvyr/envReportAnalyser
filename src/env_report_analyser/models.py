"""Plain dataclasses shared across modules (easy to serialise)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ExtractedEntities:
    locations: list = field(default_factory=list)
    pollutants: list = field(default_factory=list)
    severity_cues: list = field(default_factory=list)
    dates: list = field(default_factory=list)
    media: list = field(default_factory=list)          # subset of air/water/soil
    vulnerable_groups: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SeverityScore:
    score: float = 0.0          # 0..100
    band: str = "low"           # low | moderate | high | critical
    reasons: list = field(default_factory=list)  # transparent rule hits

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AnalysisResult:
    report_id: str
    text_preview: str
    entities: ExtractedEntities
    severity: SeverityScore
    summary: str = ""
    provider: str = "mock"
    cluster_id: int = -1
    truncated: bool = False

    def to_dict(self) -> dict:
        d = asdict(self)
        return d
