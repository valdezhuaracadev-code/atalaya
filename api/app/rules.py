import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Operator = Literal["gte", "lte", "gt", "lt"]


class Threshold(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    metric: str
    operator: Operator
    value: float = Field(allow_inf_nan=False)
    action_id: str
    enabled: bool = True


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    severity: Literal["informativa", "baja", "media", "alta"]


class RuleEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str
    matched: bool
    action_id: str | None
    actual_value: float | None = None
    disposition: Literal["matched", "not_matched", "metric_unavailable", "disabled"] = "not_matched"


def evaluate_thresholds(
    metrics: dict[str, float], thresholds: list[Threshold]
) -> list[RuleEvaluation]:
    """Deterministically match threshold data; never emit recommendations."""
    evaluations = []
    operators = {
        "gte": lambda actual, expected: actual >= expected,
        "lte": lambda actual, expected: actual <= expected,
        "gt": lambda actual, expected: actual > expected,
        "lt": lambda actual, expected: actual < expected,
    }
    for threshold in thresholds:
        if not threshold.enabled:
            evaluations.append(
                RuleEvaluation(
                    rule_id=threshold.id,
                    matched=False,
                    action_id=None,
                    disposition="disabled",
                )
            )
            continue
        if threshold.metric not in metrics:
            evaluations.append(
                RuleEvaluation(
                    rule_id=threshold.id,
                    matched=False,
                    action_id=None,
                    disposition="metric_unavailable",
                )
            )
            continue
        actual = metrics[threshold.metric]
        if isinstance(actual, bool) or not isinstance(actual, (int, float)) or not math.isfinite(actual):
            raise ValueError(f"métrica no válida: {threshold.metric}")
        matched = operators[threshold.operator](float(actual), threshold.value)
        evaluations.append(
            RuleEvaluation(
                rule_id=threshold.id,
                matched=matched,
                action_id=threshold.action_id if matched else None,
                actual_value=float(actual),
                disposition="matched" if matched else "not_matched",
            )
        )
    return evaluations
