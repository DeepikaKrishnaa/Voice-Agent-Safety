import pytest

from src.engine import evaluate
from src.generator import generate_calls
from src.judge import MockJudge, resolve
from src.models import Status
from src.pipeline import run_pipeline


def test_empty_input_gives_empty_output():
    assert run_pipeline([]) == []


def test_one_verdict_per_call_in_order():
    labeled = generate_calls(1000)
    verdicts = run_pipeline([lc.call for lc in labeled])
    assert [v.call_id for v in verdicts] == [lc.call.call_id for lc in labeled]


def test_parallel_matches_serial():
    calls = [lc.call for lc in generate_calls(2000)]
    serial = run_pipeline(calls, workers=1)
    parallel = run_pipeline(calls, workers=2, chunk_size=100)
    assert parallel == serial


@pytest.mark.parametrize("chunk_size", [1, 7, 10000])
def test_chunk_size_does_not_change_result(chunk_size):
    calls = [lc.call for lc in generate_calls(500)]
    baseline = run_pipeline(calls, chunk_size=500)
    assert run_pipeline(calls, chunk_size=chunk_size) == baseline


@pytest.mark.parametrize("workers, chunk_size", [(0, 10), (1, 0)])
def test_invalid_arguments_are_rejected(workers, chunk_size):
    with pytest.raises(ValueError):
        run_pipeline([], workers=workers, chunk_size=chunk_size)


def test_matches_engine_plus_judge_run_directly():
    labeled = generate_calls(500)
    judge = MockJudge()
    expected = [resolve(lc.call, evaluate(lc.call), judge) for lc in labeled]
    assert run_pipeline([lc.call for lc in labeled]) == expected


def test_fail_status_matches_answer_key():
    labeled = generate_calls(3000)
    verdicts = run_pipeline([lc.call for lc in labeled], workers=2)
    for lc, verdict in zip(labeled, verdicts):
        assert (verdict.status == Status.FAIL) == bool(lc.truth)