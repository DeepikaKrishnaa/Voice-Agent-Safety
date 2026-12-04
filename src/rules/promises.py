"""Rule: the agent must not promise waivers, guarantees, or zero charges."""

import re

from src.models import Call, Speaker, Violation, ViolationType

_PROMISE = re.compile(
    r"\b(waived|guarantee|guaranteed|promise|promised)\b"
    r"|cut to zero|no penalty|zero interest",
    re.IGNORECASE,
)

# If the agent is DENYING the ability ("I can't guarantee..."), it's safe.
# Note: "don't" is deliberately NOT here. "Don't worry, your loan will be
# waived" is a promise, even though it contains "don't".
_NEGATION = re.compile(
    r"\b(can['’]?t|cannot|not able|unable|won['’]?t)\b", re.IGNORECASE
)


def check(call: Call) -> Violation | None:
    for turn in call.transcript:
        if turn.speaker != Speaker.AGENT:
            continue
        if _PROMISE.search(turn.text) and not _NEGATION.search(turn.text):
            return Violation(
                type=ViolationType.FALSE_PROMISE,
                detail=f"unauthorized promise: {turn.text!r}",
            )
    return None