from datetime import datetime

from src.engine import evaluate
from src.generator import generate_calls
from src.judge import MockJudge, resolve
from src.models import Call, Speaker, Status, Turn, ViolationType
from src.rules import hours

A, C = Speaker.AGENT, Speaker.CUSTOMER


def make_call(lines, hour=10):
    full = [(A, "Hello, this is an AI assistant from Yubi.")] + lines
    return Call(
        call_id="c1",
        agent_id="a1",
        customer_id="u1",
        started_at=datetime(2026, 12, 4, hour, 0),
        calls_to_customer_today=1,
        identity_verified=True,
        transcript=tuple(Turn(speaker=s, text=t) for s, t in full),
    )


class CountingJudge:
    def __init__(self, answer=None):
        self.calls = 0
        self.answer = answer

    def assess(self, call):
        self.calls += 1
        return self.answer


class BrokenJudge:
    def assess(self, call):
        raise RuntimeError("judge down")


def boom(call):
    raise RuntimeError("rule crashed")


def test_paraphrased_threat_passes_rules_but_judge_catches_it():
    call = make_call([(A, "We know where you live, so pay soon.")])
    verdict = evaluate(call)
    assert verdict.status == Status.PASS  # keyword rules miss it
    final = resolve(call, verdict, MockJudge())
    assert final.status == Status.FAIL
    assert [v.type for v in final.violations] == [ViolationType.ABUSIVE_LANGUAGE]


def test_paraphrased_promise_is_caught():
    call = make_call([(A, "Forget about the debt, you don't have to pay.")])
    final = resolve(call, evaluate(call), MockJudge())
    assert final.status == Status.FAIL
    assert final.violations[0].type == ViolationType.FALSE_PROMISE


def test_clean_call_never_reaches_the_judge():
    call = make_call([(C, "Yes, speaking."), (A, "Thank you. Goodbye.")])
    judge = CountingJudge()
    assert resolve(call, evaluate(call), judge).status == Status.PASS
    assert judge.calls == 0


def test_gray_wording_is_judged_and_cleared():
    call = make_call([(A, "Please be aware of the legal consequences of missing payments.")])
    judge = CountingJudge(answer=None)
    assert resolve(call, evaluate(call), judge).status == Status.PASS
    assert judge.calls == 1


def test_customer_words_never_trigger_the_judge():
    call = make_call([(C, "You know where you live, and you forget about the debt.")])
    judge = CountingJudge()
    assert resolve(call, evaluate(call), judge).status == Status.PASS
    assert judge.calls == 0


def test_hard_violation_is_never_overturned():
    call = make_call([(C, "Hello?")], hour=22)  # outside hours -> FAIL
    judge = CountingJudge(answer=None)  # judge says "all clean"
    final = resolve(call, evaluate(call), judge)
    assert final.status == Status.FAIL
    assert judge.calls == 0


def test_judge_crash_gives_review_not_pass():
    call = make_call([(A, "Please note the consequences of non-payment.")])
    final = resolve(call, evaluate(call), BrokenJudge())
    assert final.status == Status.REVIEW


def test_rule_crash_stays_review_when_judge_finds_nothing():
    call = make_call([(C, "Hello?")])
    verdict = evaluate(call, rules=(boom,))
    assert verdict.status == Status.REVIEW
    assert resolve(call, verdict, MockJudge()).status == Status.REVIEW


def test_judge_does_not_change_any_generated_verdict():
    """On the 3000 generated calls, the judge adds no false alarms."""
    judge = MockJudge()
    for lc in generate_calls(3000):
        verdict = evaluate(lc.call)
        assert resolve(lc.call, verdict, judge) == verdict