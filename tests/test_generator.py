from src.generator import (
    ALLOWED_END_HOUR,
    ALLOWED_START_HOUR,
    MAX_CALLS_PER_DAY,
    generate_calls,
)
from src.models import Speaker, ViolationType


def test_returns_requested_number_of_calls():
    assert len(generate_calls(100)) == 100


def test_same_seed_gives_identical_output():
    assert generate_calls(200, seed=7) == generate_calls(200, seed=7)


def test_different_seed_gives_different_output():
    assert generate_calls(200, seed=1) != generate_calls(200, seed=2)


def test_call_ids_are_unique():
    ids = [lc.call.call_id for lc in generate_calls(500)]
    assert len(ids) == len(set(ids))


def test_every_violation_type_and_clean_calls_appear():
    labeled = generate_calls(3000)
    seen = set().union(*(lc.truth for lc in labeled))
    assert seen == set(ViolationType)
    assert any(not lc.truth for lc in labeled)


def test_hours_labels_match_the_call():
    for lc in generate_calls(1000):
        hour = lc.call.started_at.hour
        outside = hour < ALLOWED_START_HOUR or hour >= ALLOWED_END_HOUR
        assert outside == (ViolationType.OUTSIDE_HOURS in lc.truth)


def test_frequency_labels_match_the_call():
    for lc in generate_calls(1000):
        too_many = lc.call.calls_to_customer_today > MAX_CALLS_PER_DAY
        assert too_many == (ViolationType.EXCESSIVE_FREQUENCY in lc.truth)


def test_disclosure_labels_match_the_call():
    for lc in generate_calls(1000):
        first_agent_line = next(
            t.text for t in lc.call.transcript if t.speaker == Speaker.AGENT
        )
        disclosed = " AI " in f" {first_agent_line} "
        assert disclosed == (ViolationType.MISSING_DISCLOSURE not in lc.truth)


def test_privacy_leak_only_on_unverified_calls():
    for lc in generate_calls(1000):
        if ViolationType.PRIVACY_LEAK in lc.truth:
            assert lc.call.identity_verified is False