from datetime import datetime

import pytest
from pydantic import ValidationError

from src.models import Call, Speaker, Turn


def make_call():
    return Call(
        call_id="c1",
        agent_id="a1",
        customer_id="u1",
        started_at=datetime(2026, 12, 4, 10, 30),
        calls_to_customer_today=1,
        identity_verified=True,
        transcript=(Turn(speaker=Speaker.AGENT, text="Hello"),),
    )


def test_call_can_be_created():
    assert make_call().call_id == "c1"


def test_call_is_immutable():
    call = make_call()
    with pytest.raises(ValidationError):
        call.call_id = "changed"


def test_frequency_must_be_at_least_one():
    with pytest.raises(ValidationError):
        Call(
            call_id="c2", agent_id="a1", customer_id="u1",
            started_at=datetime(2026, 12, 4, 10, 30),
            calls_to_customer_today=0,
            identity_verified=True,
            transcript=(),
        )