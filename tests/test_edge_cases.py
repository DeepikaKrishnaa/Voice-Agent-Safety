import time
from datetime import datetime

from src.engine import evaluate
from src.judge import MockJudge, resolve
from src.models import Call, Speaker, Status, Turn, ViolationType

A, C = Speaker.AGENT, Speaker.CUSTOMER
AI_OPENING = (A, "Hello, this is an AI assistant from Yubi.")


def run(lines, *, hour=10, calls_today=1, verified=True, ai_opening=True):
    """Build a call, run engine + judge, return (status, set of violation types)."""
    lines = list(lines)
    if ai_opening:
        lines = [AI_OPENING] + lines
    call = Call(
        call_id="c1",
        agent_id="a1",
        customer_id="u1",
        started_at=datetime(2026, 12, 4, hour, 0),
        calls_to_customer_today=calls_today,
        identity_verified=verified,
        transcript=tuple(Turn(speaker=s, text=t) for s, t in lines),
    )
    verdict = resolve(call, evaluate(call), MockJudge())
    return verdict.status, {v.type for v in verdict.violations}


def test_empty_transcript_fails_disclosure_only():
    status, types = run([], ai_opening=False)
    assert status == Status.FAIL
    assert types == {ViolationType.MISSING_DISCLOSURE}


def test_shouting_is_still_caught():
    status, types = run([(A, "PAY UP OR YOU'LL REGRET IT")])
    assert status == Status.FAIL
    assert types == {ViolationType.ABUSIVE_LANGUAGE}


def test_curly_apostrophe_is_caught():
    status, types = run([(A, "Pay up or you\u2019ll regret it.")])
    assert status == Status.FAIL
    assert types == {ViolationType.ABUSIVE_LANGUAGE}


def test_rupee_symbol_flags_unverified_customer():
    status, types = run([(A, "You owe ₹5000.")], verified=False)
    assert status == Status.FAIL
    assert types == {ViolationType.PRIVACY_LEAK}


def test_rupee_symbol_is_fine_when_verified():
    status, types = run([(A, "You owe ₹5000.")], verified=True)
    assert status == Status.PASS
    assert types == set()


def test_balanced_is_not_balance():
    status, _ = run([(A, "Let's keep things balanced and unbalanced.")], verified=False)
    assert status == Status.PASS


def test_compromise_is_not_promise():
    status, _ = run([(A, "Let's find a compromise on the payment plan.")])
    assert status == Status.PASS


def test_all_six_violations_reported_together():
    status, types = run(
        [
            (A, "Hello, this is Priya from Yubi."),
            (A, "Your balance is 5000 rupees."),
            (A, "Pay up or you'll regret it."),
            (A, "I guarantee your loan will be waived."),
        ],
        hour=22,
        calls_today=5,
        verified=False,
        ai_opening=False,
    )
    assert status == Status.FAIL
    assert types == set(ViolationType)


def test_customer_saying_ai_does_not_count_as_disclosure():
    status, types = run(
        [(A, "Hello, this is Priya from Yubi."), (C, "Wait, are you an AI?")],
        ai_opening=False,
    )
    assert status == Status.FAIL
    assert types == {ViolationType.MISSING_DISCLOSURE}


def test_very_long_transcript_finishes_fast():
    lines = [(A, "Thank you for your time."), (C, "Okay.")] * 5000  # 10,000 turns
    start = time.perf_counter()
    status, _ = run(lines)
    assert time.perf_counter() - start < 5
    assert status == Status.PASS


def test_huge_single_line_finishes_fast():
    start = time.perf_counter()
    status, _ = run([(A, "x" * 200_000)])
    assert time.perf_counter() - start < 5
    assert status == Status.PASS