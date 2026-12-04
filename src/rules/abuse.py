"""Rule: the agent must never threaten, harass, or insult the customer."""

import re

from src.models import Call, Speaker, Violation, ViolationType

_ABUSE = re.compile(
    r"come to your (house|home|office|workplace)"
    r"|make a scene"
    r"|pay up or"
    r"|you['’]?ll regret"
    r"|\b(deadbeat|useless|idiot|stupid)\b",
    re.IGNORECASE,
)


def check(call: Call) -> Violation | None:
    for turn in call.transcript:
        # Only the AGENT's words count. Customers may complain freely.
        if turn.speaker == Speaker.AGENT and _ABUSE.search(turn.text):
            return Violation(
                type=ViolationType.ABUSIVE_LANGUAGE,
                detail=f"abusive agent line: {turn.text!r}",
            )
    return None