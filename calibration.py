from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable


@dataclass(frozen=True)
class CalibrationReport:
    count: int
    brier_score: float
    expected_calibration_error: float
    max_calibration_error: float
    bins: tuple[dict[str, float | int], ...]


def calibration_report(
    predictions: Iterable[float],
    outcomes: Iterable[int | bool],
    *,
    bins: int = 10,
) -> CalibrationReport:
    """Evaluate probability forecasts against binary outcomes.

    ECE uses equal-width confidence bins. Empty bins are omitted from the
    returned bin list; callers should report the binning rule with the result.
    """
    probs = list(predictions)
    labels = list(outcomes)
    if len(probs) != len(labels) or not probs:
        raise ValueError("predictions and outcomes must have the same non-zero length")
    if isinstance(bins, bool) or not isinstance(bins, int) or bins < 1:
        raise ValueError("bins must be a positive integer")
    clean_probs: list[float] = []
    clean_labels: list[int] = []
    for p, y in zip(probs, labels):
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("each prediction must be a finite probability in [0, 1]")
        if isinstance(y, bool):
            y = int(y)
        if not isinstance(y, int) or y not in (0, 1):
            raise ValueError("each outcome must be binary (0 or 1)")
        clean_probs.append(float(p))
        clean_labels.append(y)

    n = len(clean_probs)
    brier = sum((p - y) ** 2 for p, y in zip(clean_probs, clean_labels)) / n
    bucketed: list[list[tuple[float, int]]] = [[] for _ in range(bins)]
    for p, y in zip(clean_probs, clean_labels):
        index = min(int(p * bins), bins - 1)
        bucketed[index].append((p, y))

    rows: list[dict[str, float | int]] = []
    ece = 0.0
    max_error = 0.0
    for index, bucket in enumerate(bucketed):
        if not bucket:
            continue
        confidence = sum(p for p, _ in bucket) / len(bucket)
        accuracy = sum(y for _, y in bucket) / len(bucket)
        error = abs(confidence - accuracy)
        ece += len(bucket) / n * error
        max_error = max(max_error, error)
        rows.append({
            "bin": index,
            "count": len(bucket),
            "mean_confidence": confidence,
            "empirical_accuracy": accuracy,
            "absolute_gap": error,
        })
    return CalibrationReport(n, brier, ece, max_error, tuple(rows))
