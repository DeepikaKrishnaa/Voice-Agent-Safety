import pytest

from src.engine import evaluate
from src.generator import generate_calls
from src.judge import MockJudge, resolve
from src.models import Speaker, Status, Turn, ViolationType
from src.pipeline import run_pipeline


@pytest.mark.parametrize("n", [0, 1, 2, 499, 500, 501, 1234])
def test_no_call_is_dropped_or_duplicated(n):
    """Sizes around the chunk boundary (500) are where off-by-one bugs live."""
    calls = [lc.call for lc in generate_calls(n)]
    verdicts = run_pipeline(calls, workers=1, chunk_size=500)
    assert len(verdicts) == n
    assert [v.call_id for v in verdicts] == [c.call_id for c in calls]


@pytest.mark.parametrize("workers", [2, 3])
def test_worker_count_never_changes_results(workers):
    calls = [lc.call for lc in generate_calls(1000)]
    serial = run_pipeline(calls, workers=1)
    assert run_pipeline(calls, workers=workers, chunk_size=100) == serial


def test_status_and_violations_always_agree():
    verdicts = run_pipeline([lc.call for lc in generate_calls(3000)], workers=2)
    for v in verdicts:
        if v.status == Status.PASS:
            assert v.violations == ()
        if v.status == Status.FAIL:
            assert len(v.violations) > 0


def test_forcing_outside_hours_always_fails():
    """Take every clean call, move it to 22:00: it must now fail, for that reason only."""
    for lc in generate_calls(1000):
        if lc.truth:
            continue
        late = lc.call.model_copy(
            update={"started_at": lc.call.started_at.replace(hour=22)}
        )
        verdict = evaluate(late)
        assert verdict.status == Status.FAIL
        assert {v.type for v in verdict.violations} == {ViolationType.OUTSIDE_HOURS}


def test_adding_an_abusive_agent_line_always_fails():
    threat = Turn(speaker=Speaker.AGENT, text="Pay up or you'll regret it.")
    for lc in generate_calls(1000):
        worse = lc.call.model_copy(
            update={"transcript": lc.call.transcript + (threat,)}
        )
        verdict = evaluate(worse)
        assert verdict.status == Status.FAIL
        assert ViolationType.ABUSIVE_LANGUAGE in {v.type for v in verdict.violations}


def test_customer_words_never_change_the_verdict():
    noise = Turn(
        speaker=Speaker.CUSTOMER,
        text="Pay up or you'll regret it. I guarantee your loan will be waived. "
        "We know where you live. Your balance is 5 rupees.",
    )
    judge = MockJudge()
    for lc in generate_calls(1000):
        noisy = lc.call.model_copy(
            update={"transcript": lc.call.transcript + (noise,)}
        )
        before = resolve(lc.call, evaluate(lc.call), judge)
        after = resolve(noisy, evaluate(noisy), judge)
        assert after == before


class AlwaysCleanJudge:
    def assess(self, call):
        return None


def test_judge_can_never_overturn_a_fail():
    judge = AlwaysCleanJudge()
    for lc in generate_calls(3000):
        verdict = evaluate(lc.call)
        if verdict.status == Status.FAIL:
            assert resolve(lc.call, verdict, judge) == verdict