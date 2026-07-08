from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class AutoReply:
    id: str
    user_question: str
    auto_reply: str


@dataclass(frozen=True)
class HumanReference:
    id: str
    human_reference: str
    annotator_notes: str


@dataclass(frozen=True)
class EvalCase:
    id: str
    user_question: str
    auto_reply: str
    human_reference: str
    annotator_notes: str


@dataclass
class CaseFeatures:
    intent: str = "unknown"
    needs_lookup: bool = False
    emotion: str = "neutral"
    risk_domain: str = "none"
    multi_intent: bool = False


@dataclass
class MetricScores:
    accuracy: int
    usefulness: int
    tone: int
    groundedness: int

    def validate(self) -> None:
        values = {
            "accuracy": self.accuracy,
            "usefulness": self.usefulness,
            "tone": self.tone,
            "groundedness": self.groundedness,
        }
        for name, value in values.items():
            if not isinstance(value, int) or value < 0 or value > 5:
                raise ValueError(f"{name} must be an integer from 0 to 5, got {value!r}")


@dataclass
class JudgeResult:
    scores: MetricScores
    labels: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    recommendation: str = ""
    confidence: float = 1.0


@dataclass
class CaseEvaluation:
    id: str
    user_question: str
    auto_reply: str
    human_reference: str
    annotator_notes: str
    features: CaseFeatures
    scores: MetricScores
    overall_score: float
    grade: str
    labels: list[str]
    risk_flags: list[str]
    evidence: list[str]
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
