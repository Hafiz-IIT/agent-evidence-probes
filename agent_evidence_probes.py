from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import Callable, Iterable, Sequence
import time


class Decision(str, Enum):
    ACT = "ACT"
    VERIFY = "VERIFY"
    ESCALATE = "ESCALATE"


@dataclass(frozen=True)
class Evidence:
    claim: str
    source: str
    confidence: float
    observed_at: float
    ttl_seconds: float = 3600.0
    independent_group: str | None = None
    claim_key: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.claim, str) or not self.claim.strip():
            raise ValueError("claim must be a non-empty string")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source must be a non-empty string")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not isfinite(float(self.confidence)) or not 0.0 <= float(self.confidence) <= 1.0:
            raise ValueError("confidence must be finite and within [0, 1]")
        if isinstance(self.observed_at, bool) or not isinstance(self.observed_at, (int, float)) or not isfinite(float(self.observed_at)):
            raise ValueError("observed_at must be finite")
        if isinstance(self.ttl_seconds, bool) or not isinstance(self.ttl_seconds, (int, float)) or not isfinite(float(self.ttl_seconds)) or float(self.ttl_seconds) < 0.0:
            raise ValueError("ttl_seconds must be finite and non-negative")
        if self.independent_group is not None:
            if not isinstance(self.independent_group, str) or not self.independent_group.strip():
                raise ValueError("independent_group must be a non-empty string when supplied")
        if self.claim_key is not None:
            if not isinstance(self.claim_key, str) or not self.claim_key.strip():
                raise ValueError("claim_key must be a non-empty string when supplied")

    def is_fresh(self, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        if isinstance(now, bool) or not isinstance(now, (int, float)) or not isfinite(now):
            raise ValueError("now must be finite")
        age = now - float(self.observed_at)
        return 0.0 <= age <= float(self.ttl_seconds)


@dataclass(frozen=True)
class ProbeResult:
    decision: Decision
    support_score: float
    fresh_count: int
    independent_count: int
    conflicting_claims: tuple[str, ...]
    reasons: tuple[str, ...]


def _normalized_confidence(value: float) -> float:
    value = float(value)
    if not isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError("confidence must be finite and within [0, 1]")
    return value


def detect_conflicts(evidence: Sequence[Evidence]) -> tuple[str, ...]:
    """Detect disagreement only within an explicitly shared proposition key.

    Free-form claim strings are not semantically interpreted. Without a
    claim_key, two different strings may describe unrelated facts and are not
    treated as a contradiction.
    """
    values_by_key: dict[str, set[str]] = {}
    for item in evidence:
        if item.claim_key is None:
            continue
        key = item.claim_key.strip().casefold()
        value = item.claim.strip().casefold()
        values_by_key.setdefault(key, set()).add(value)

    conflicts = []
    for key, values in sorted(values_by_key.items()):
        if len(values) > 1:
            conflicts.extend(f"{key}={value}" for value in sorted(values))
    return tuple(conflicts)


def _grouped_support(
    evidence: Iterable[Evidence],
    now: float,
    source_group_resolver: Callable[[str], str | None] | None,
) -> dict[str, float]:
    """Aggregate only groups resolved by an injected trusted source registry.

    Caller-provided independent_group metadata is deliberately ignored. Without
    a trusted resolver, no source is credited as independent and action gating
    fails closed. The resolver must authenticate source lineage outside this
    library; a simple caller-controlled mapping is not a trust boundary.
    """
    if source_group_resolver is None:
        return {}
    if not callable(source_group_resolver):
        raise TypeError("source_group_resolver must be callable")
    by_source: dict[str, dict[str, object]] = {}
    for item in evidence:
        if not item.is_fresh(now):
            continue
        source = item.source.strip().casefold()
        resolved = source_group_resolver(item.source)
        if not isinstance(resolved, str) or not resolved.strip():
            continue
        group = resolved.strip().casefold()
        record = by_source.setdefault(source, {"groups": set(), "confidence": 0.0})
        record["groups"].add(group)
        record["confidence"] = max(
            float(record["confidence"]),
            _normalized_confidence(item.confidence),
        )

    best_by_group: dict[str, float] = {}
    for source, record in by_source.items():
        groups = record["groups"]
        # A source that resolves inconsistently is not credited at all.
        # Giving it a synthetic unique group would accidentally let it count
        # as independent from sources mapped to either conflicting group.
        if len(groups) != 1:
            continue
        effective_group = next(iter(groups))
        best_by_group[effective_group] = max(
            best_by_group.get(effective_group, 0.0),
            float(record["confidence"]),
        )
    return best_by_group


def support_score(evidence: Iterable[Evidence], target_claim: str, now: float | None = None, *, source_group_resolver: Callable[[str], str | None] | None = None) -> float:
    """Return a heuristic support index, not a calibrated probability.

    The noisy-OR-style aggregation assumes independence between groups. Groups
    are credited only when resolved by the injected trusted source registry.
    """
    now = time.time() if now is None else now
    if isinstance(now, bool) or not isinstance(now, (int, float)) or not isfinite(now):
        raise ValueError("now must be finite")
    if not isinstance(target_claim, str) or not target_claim.strip():
        raise ValueError("target_claim must be a non-empty string")
    target = target_claim.strip().casefold()
    usable = [
        e for e in evidence
        if e.claim.strip().casefold() == target
    ]
    best_by_group = _grouped_support(usable, now, source_group_resolver)
    remaining_risk = 1.0
    for confidence in best_by_group.values():
        remaining_risk *= 1.0 - confidence
    return 1.0 - remaining_risk


def probe(
    evidence: Sequence[Evidence],
    target_claim: str,
    *,
    act_threshold: float = 0.90,
    min_independent_sources: int = 2,
    now: float | None = None,
    source_group_resolver: Callable[[str], str | None] | None = None,
) -> ProbeResult:
    now = time.time() if now is None else now
    if isinstance(now, bool) or not isinstance(now, (int, float)) or not isfinite(now):
        raise ValueError("now must be finite")
    if isinstance(act_threshold, bool) or not isinstance(act_threshold, (int, float)) or not isfinite(act_threshold) or not 0.0 <= act_threshold <= 1.0:
        raise ValueError("act_threshold must be finite and within [0, 1]")
    if isinstance(min_independent_sources, bool) or not isinstance(min_independent_sources, int) or min_independent_sources < 1:
        raise ValueError("min_independent_sources must be a positive integer")
    if not isinstance(target_claim, str) or not target_claim.strip():
        raise ValueError("target_claim must be a non-empty string")

    fresh = [e for e in evidence if e.is_fresh(now)]
    matching = [e for e in fresh if e.claim.strip().casefold() == target_claim.strip().casefold()]
    groups = _grouped_support(matching, now, source_group_resolver)
    conflicts = detect_conflicts(fresh)
    # Reuse the already-resolved groups so the trust registry is consulted only
    # once per evidence item; count and score must share one provenance snapshot.
    remaining_risk = 1.0
    for confidence in groups.values():
        remaining_risk *= 1.0 - confidence
    score = 1.0 - remaining_risk

    reasons: list[str] = []
    if conflicts:
        reasons.append("fresh evidence contains a keyed proposition conflict")
    if len(groups) < min_independent_sources:
        reasons.append("insufficient declared independent support")
    if score < act_threshold:
        reasons.append("heuristic support index below action threshold")

    if conflicts:
        decision = Decision.ESCALATE
    elif score >= act_threshold and len(groups) >= min_independent_sources:
        decision = Decision.ACT
    else:
        decision = Decision.VERIFY

    return ProbeResult(
        decision=decision,
        support_score=round(score, 6),
        fresh_count=len(fresh),
        independent_count=len(groups),
        conflicting_claims=conflicts,
        reasons=tuple(reasons),
    )


if __name__ == "__main__":
    now = time.time()
    sample = [
        Evidence("document-valid", "ocr", 0.95, now, independent_group="digital"),
        Evidence("document-valid", "registry", 0.90, now, independent_group="external"),
    ]
    print(probe(sample, "document-valid"))
