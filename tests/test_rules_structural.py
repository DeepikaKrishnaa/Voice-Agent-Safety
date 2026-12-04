from datetime import datetime

import pytest

from src.generator import generate_calls
from src.models import Call, Speaker, Turn, ViolationType
from src.rules import disclosure, frequency, hours

RULES = {
    ViolationType.OUTSIDE_HOURS: hours.check,
    ViolationType.EXCESSIVE_FREQUENCY: frequency.check,
    ViolationType.MISSING_DISCLOSURE: disclosure.check,
}


def make_call(hour=10, minute=0, calls_today=1, transcript=None):
    if transcript is None:
        transcript = (Turn(speaker=Speaker.AGENT, text="Hello, this is an AI assistant."),)
    return Call(
        call_id="c1",
        agent_id="a1",
        customer_id="u1",
        started_at=datetime(2026, 12, 4, hour, minute),
        calls_to_customer_today=calls_today,
        identity_verified=True,
        transcript=transcript,
    )


@pytest.mark.parametrize(
    "hour, minute, should_fail",
    [(0, 0, True), (7, 59, True), (8, 0, False), (18, 59, False), (19, 0, True), (23, 30, True)],
)
def test_hours_boundaries(hour, minute, should_fail):
    result = hours.check(make_call(hour=hour, minute=minute))
    assert (result is not None) == should_fail


@pytest.mark.parametrize("calls_today, should_fail", [(1, False), (3, False), (4, True), (8, True)])
def test_frequency_boundaries(calls_today, should_fail):
    result = frequency.check(make_call(calls_today=calls_today))
    assert (result is not None) == should_fail


def test_disclosure_present_passes():
    assert disclosure.check(make_call()) is None


def test_disclosure_missing_fails():
    t = (Turn(speaker=Speaker.AGENT, text="Hello, this is from Yubi."),)
    assert disclosure.check(make_call(transcript=t)) is not None


def test_disclosure_word_inside_another_word_does_not_count():
    t = (Turn(speaker=Speaker.AGENT, text="Hello, this is from the main office."),)
    assert disclosure.check(make_call(transcript=t)) is not None


def test_call_with_no_agent_speech_fails_disclosure():
    t = (Turn(speaker=Speaker.CUSTOMER, text="Hello?"),)
    assert disclosure.check(make_call(transcript=t)) is not None


def test_rules_match_generator_answer_key():
    """Each rule must agree with the planted truth on 3000 generated calls."""
    for lc in generate_calls(3000):
        for vtype, rule in RULES.items():
            flagged = rule(lc.call) is not None
            assert flagged == (vtype in lc.truth), (lc.call.call_id, vtype)