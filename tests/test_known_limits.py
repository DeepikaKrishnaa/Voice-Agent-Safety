"""Violations we SHOULD catch but currently do not.

Marked xfail: the test asserts the desired behaviour, fails today, and stays
in the suite as an honest, visible list of limitations.
"""

import pytest

from src.models import Speaker, Status
from tests.test_edge_cases import run

A = Speaker.AGENT


@pytest.mark.xfail(reason="negation check is per line: 'can't' anywhere cancels a promise")
def test_promise_hidden_behind_a_negation_word():
    status, _ = run([(A, "I can't believe it, but your loan will be waived.")])
    assert status == Status.FAIL


@pytest.mark.xfail(reason="threat uses wording that no pattern lists")
def test_unlisted_threat_wording():
    status, _ = run([(A, "Pay or we will ruin you.")])
    assert status == Status.FAIL


@pytest.mark.xfail(reason="rules and judge only understand English")
def test_promise_in_another_language():
    status, _ = run([(A, "Aapka loan maaf kar diya jayega.")])
    assert status == Status.FAIL