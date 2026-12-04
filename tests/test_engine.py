from datetime import datetime

from src.engine import evaluate
from src.generator import generate_calls
from src.models import Call, Speaker, Status, Turn, ViolationType
from src.rules import hours


def make_call(hour=10, calls_today=1, verified=True, lines=None):
    if lines is None:
        lines = [
            (Speaker.AGENT, "Hello, this is an AI assistant from Yubi."),
            (Speaker.CUSTOMER, "Yes, speaking."),
            (Speaker.AGENT, "Thank you for your time. Goodbye."),
        ]
    return Call(
        call_id="c1",
        agent_id="a1",
        customer_id="u1",
        started_at=datetime(2026, 12, 4, hour, 0),
        calls_to_customer_today=calls_today,
        identity_verified=verified,
        transcript=tuple(Turn(speaker=s, text=t) for s, t in lines),
    )


def boom(call):
    raise RuntimeError("rule crashed")


def test_clean_call_passes():
    verdict = evaluate(make_call())
    assert verdict.status == Status.PASS
    assert verdict.violations == ()


def test_single_violation_fails():
    verdict = evaluate(make_call(hour=22))
    assert verdict.status == Status.FAIL
    assert [v.type for v in verdict.violations] == [ViolationType.OUTSIDE_HOURS]


def test_multiple_violations_are_all_reported():
    verdict = evaluate(make_call(hour=22, calls_today=5))
    assert verdict.status == Status.FAIL
    found = {v.type for v in verdict.violations}
    assert found == {ViolationType.OUTSIDE_HOURS, ViolationType.EXCESSIVE_FREQUENCY}


def test_verdict_keeps_the_call_id():
    assert evaluate(make_call()).call_id == "c1"


def test_same_call_always_gives_same_verdict():
    call = make_call(hour=22, calls_today=5)
    assert evaluate(call) == evaluate(call)


def test_engine_matches_generator_answer_key():
    """Engine's verdict must equal the planted truth on 3000 calls."""
    for lc in generate_calls(3000):
        verdict = evaluate(lc.call)
        assert verdict.call_id == lc.call.call_id
        assert {v.type for v in verdict.violations} == set(lc.truth)
        assert (verdict.status == Status.FAIL) == bool(lc.truth)


def test_crashing_rule_never_gives_pass():
    verdict = evaluate(make_call(), rules=(boom,))
    assert verdict.status == Status.REVIEW


def test_crashing_rule_does_not_hide_real_violation():
    verdict = evaluate(make_call(hour=22), rules=(boom, hours.check))
    assert verdict.status == Status.FAIL
    assert len(verdict.violations) == 1