"""Rule: the agent's first line must say it is an AI."""

import re

from src.models import Call, Speaker, Violation, ViolationType

# \b means "word boundary", so "AI" matches but "FAIR" or "MAIN" do not.
_DISCLOSURE = re.compile(r"\b(ai|automated|virtual)\b", re.IGNORECASE)


def check(call: Call) -> Violation | None:
    first_agent_line = next(
        (t.text for t in call.transcript if t.speaker == Speaker.AGENT), None
    )
    if first_agent_line is not None and _DISCLOSURE.search(first_agent_line):
        return None
    return Violation(
        type=ViolationType.MISSING_DISCLOSURE,
        detail="agent's opening line does not disclose it is an AI",
    )