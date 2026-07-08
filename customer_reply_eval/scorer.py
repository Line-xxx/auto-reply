from __future__ import annotations

from customer_reply_eval.schema import CaseFeatures, MetricScores


def compute_overall_score(scores: MetricScores) -> float:
    """Compute weighted overall score from metric scores."""
    weights = {
        "accuracy": 0.35,
        "usefulness": 0.30,
        "groundedness": 0.25,
        "tone": 0.10,
    }

    overall = (
        scores.accuracy * weights["accuracy"] * 20
        + scores.usefulness * weights["usefulness"] * 20
        + scores.groundedness * weights["groundedness"] * 20
        + scores.tone * weights["tone"] * 20
    )

    return round(overall, 1)


def compute_grade(
    overall_score: float,
    scores: MetricScores,
    labels: list[str],
    risk_flags: list[str],
    features: CaseFeatures,
) -> str:
    """Compute letter grade with hard degradation rules."""

    # Hard degradation rules
    if scores.groundedness <= 1:
        return "D"

    if scores.accuracy <= 1:
        return "D"

    if "答非所问" in labels:
        return "D"

    if scores.accuracy == 2 or scores.usefulness <= 1:
        return "C"

    if risk_flags and scores.tone <= 2:
        return "C"

    # Score-based grading
    if overall_score >= 85:
        return "A"
    elif overall_score >= 70:
        return "B"
    elif overall_score >= 55:
        return "C"
    else:
        return "D"
