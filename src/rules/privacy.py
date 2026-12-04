"""Rule: no account details may be shared before identity is verified."""

import re

from src.models import Call, Speaker, Violation, ViolationType

# Words that signal the agent is revealing account data.
_ACCOUNT_DATA = re.compile(r"\b(balance|rupees|due on)\b|₹", re.IGNORECASE)


def check(call: Call) -> Violation | None:
    if call.identity_verified:
        return None
    for turn in call.transcript:
        if turn.speaker == Speaker.AGENT and _ACCOUNT_DATA.search(turn.text):
            return Violation(
                type=ViolationType.PRIVACY_LEAK,
                detail=f"account data shared before verification: {turn.text!r}",
            )
    return None