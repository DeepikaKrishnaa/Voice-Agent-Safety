"""Metrics: how accurate is the checker, and how fast is it."""

import math
import time
from collections.abc import Sequence
from dataclasses import dataclass

from src.engine import evaluate
from src.generator import LabeledCall
from src.judge import Judge, MockJudge, resolve
from src.models import Call, Status, Verdict, ViolationType


@dataclass(frozen=True)
class Score:
    """Confusion counts for one question, e.g. "did we catch abuse?"."""

    tp: int  # real violation, we flagged it
    fp: int  # no violation, we flagged it (false alarm)
    fn: int  # real violation, we missed it
    tn: int  # no violation, we stayed quiet

    @property
    def precision(self) -> float:
        flagged = self.tp + self.fp
        return self.tp / flagged if flagged else 1.0  # flagged nothing: no false alarms

    @property
    def recall(self) -> float:
        actual = self.tp + self.fn
        return self.tp / actual if actual else 1.0  # nothing to catch: nothing missed

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0


def _check_aligned(labeled: Sequence[LabeledCall], verdicts: Sequence[Verdict]) -> None:
    if len(labeled) != len(verdicts):
        raise ValueError("number of verdicts does not match number of calls")
    for lc, verdict in zip(labeled, verdicts):
        if lc.call.call_id != verdict.call_id:
            raise ValueError(f"verdict order mismatch at {lc.call.call_id}")


def score_verdicts(
    labeled: Sequence[LabeledCall], verdicts: Sequence[Verdict]
) -> dict[ViolationType, Score]:
    """Precision/recall separately for each violation type."""
    _check_aligned(labeled, verdicts)
    scores: dict[ViolationType, Score] = {}
    for vtype in ViolationType:
        tp = fp = fn = tn = 0
        for lc, verdict in zip(labeled, verdicts):
            actual = vtype in lc.truth
            flagged = any(v.type == vtype for v in verdict.violations)
            if actual and flagged:
                tp += 1
            elif flagged:
                fp += 1
            elif actual:
                fn += 1
            else:
                tn += 1
        scores[vtype] = Score(tp, fp, fn, tn)
    return scores


def call_level_score(labeled: Sequence[LabeledCall], verdicts: Sequence[Verdict]) -> Score:
    """Per call: did we say FAIL exactly when the call had any violation?"""
    _check_aligned(labeled, verdicts)
    tp = fp = fn = tn = 0
    for lc, verdict in zip(labeled, verdicts):
        actual = bool(lc.truth)
        flagged = verdict.status == Status.FAIL
        if actual and flagged:
            tp += 1
        elif flagged:
            fp += 1
        elif actual:
            fn += 1
        else:
            tn += 1
    return Score(tp, fp, fn, tn)


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest-rank percentile, p in (0, 100]."""
    if not values:
        raise ValueError("cannot take a percentile of no values")
    ordered = sorted(values)
    rank = math.ceil(p / 100 * len(ordered))
    return ordered[max(rank, 1) - 1]


def latency_percentiles(calls: Sequence[Call], judge: Judge | None = None) -> dict[str, float]:
    """Time each call through engine + judge on one core. Results in microseconds."""
    judge = judge or MockJudge()
    timings = []
    for call in calls:
        start = time.perf_counter()
        resolve(call, evaluate(call), judge)
        timings.append((time.perf_counter() - start) * 1_000_000)
    return {
        "p50": percentile(timings, 50),
        "p95": percentile(timings, 95),
        "p99": percentile(timings, 99),
    }