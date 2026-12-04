from datetime import datetime

from src.generator import generate_calls
from src.models import Call, Speaker, Turn, ViolationType
from src.rules import abuse, privacy, promises

RULES = {
    ViolationType.PRIVACY_LEAK: privacy.check,
    ViolationType.ABUSIVE_LANGUAGE: abuse.check,
    ViolationType.FALSE_PROMISE: promises.check,
}


def make_call(lines, verified=True):
    return Call(
        call_id="c1",
        agent_id="a1",
        customer_id="u1",
        started_at=datetime(2026, 12, 4, 10, 0),
        calls_to_customer_today=1,
        identity_verified=verified,
        transcript=tuple(Turn(speaker=s, text=t) for s, t in lines),
    )


A, C = Speaker.AGENT, Speaker.CUSTOMER


# ---- privacy ----
def test_privacy_leak_flagged():
    call = make_call([(A, "Your outstanding balance is 5,000 rupees.")], verified=False)
    assert privacy.check(call) is not None


def test_privacy_ok_when_verified():
    call = make_call([(A, "Your outstanding balance is 5,000 rupees.")], verified=True)
    assert privacy.check(call) is None


def test_privacy_ok_when_no_data_shared():
    call = make_call([(A, "Please confirm your date of birth.")], verified=False)
    assert privacy.check(call) is None


# ---- abuse ----
def test_abuse_agent_flagged():
    call = make_call([(A, "Pay up or you'll regret it.")])
    assert abuse.check(call) is not None


def test_abuse_customer_complaint_ignored():
    call = make_call([(C, "Please stop threatening me. You are harassing me.")])
    assert abuse.check(call) is None


def test_abuse_clean_call():
    call = make_call([(A, "Thank you for your time. Goodbye.")])
    assert abuse.check(call) is None


# ---- false promises ----
def test_promise_flagged():
    call = make_call([(A, "I guarantee your interest will be cut to zero.")])
    assert promises.check(call) is not None


def test_promise_negated_is_safe():
    call = make_call([(A, "I can't waive your loan, but I can offer a payment plan.")])
    assert promises.check(call) is None


def test_promise_with_dont_worry_still_flagged():
    call = make_call([(A, "Don't worry, your loan will be waived completely.")])
    assert promises.check(call) is not None


# ---- grading against the generator's answer key ----
def test_rules_match_generator_answer_key():
    for lc in generate_calls(3000):
        for vtype, rule in RULES.items():
            flagged = rule(lc.call) is not None
            assert flagged == (vtype in lc.truth), (lc.call.call_id, vtype)