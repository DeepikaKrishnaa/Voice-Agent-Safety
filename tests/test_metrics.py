import pytest

from src.generator import generate_calls
from src.metrics import (
    Score,
    call_level_score,
    latency_percentiles,
    percentile,
    score_verdicts,
)
from src.models import Status, Verdict, ViolationType
from src.pipeline import run_pipeline


def test_score_math():
    s = Score(tp=8, fp=2, fn=2, tn=88)
    assert s.precision == pytest.approx(0.8)
    assert s.recall == pytest.approx(0.8)
    assert s.f1 == pytest.approx(0.8)


def test_score_with_no_flags_and_no_positives():
    s = Score(tp=0, fp=0, fn=0, tn=10)
    assert s.precision == 1.0
    assert s.recall == 1.0


def test_f1_is_zero_when_everything_is_wrong():
    assert Score(tp=0, fp=5, fn=5, tn=0).f1 == 0.0


@pytest.mark.parametrize("p, expected", [(50, 50), (95, 95), (100, 100)])
def test_percentile_nearest_rank(p, expected):
    assert percentile(list(range(1, 101)), p) == expected


def test_percentile_of_nothing_is_an_error():
    with pytest.raises(ValueError):
        percentile([], 50)


def test_scores_are_perfect_on_generated_data():
    labeled = generate_calls(3000)
    verdicts = run_pipeline([lc.call for lc in labeled])
    for vtype, s in score_verdicts(labeled, verdicts).items():
        assert s.precision == 1.0 and s.recall == 1.0, vtype


def test_a_missed_violation_is_counted_as_false_negative():
    labeled = generate_calls(300)
    verdicts = run_pipeline([lc.call for lc in labeled])
    i = next(i for i, lc in enumerate(labeled) if lc.truth)
    verdicts[i] = Verdict(call_id=labeled[i].call.call_id, status=Status.PASS)
    vtype = next(iter(labeled[i].truth))
    scores = score_verdicts(labeled, verdicts)
    assert scores[vtype].fn == 1
    assert scores[vtype].recall < 1.0


def test_misaligned_verdicts_are_rejected():
    labeled = generate_calls(10)
    verdicts = run_pipeline([lc.call for lc in labeled])
    with pytest.raises(ValueError):
        score_verdicts(labeled, verdicts[:-1])


def test_call_level_score_is_perfect_on_generated_data():
    labeled = generate_calls(1000)
    verdicts = run_pipeline([lc.call for lc in labeled])
    s = call_level_score(labeled, verdicts)
    assert s.precision == 1.0 and s.recall == 1.0


def test_latency_percentiles_are_ordered():
    calls = [lc.call for lc in generate_calls(200)]
    lat = latency_percentiles(calls)
    assert set(lat) == {"p50", "p95", "p99"}
    assert 0 < lat["p50"] <= lat["p95"] <= lat["p99"]