"""Judge for gray-area calls: catches paraphrases the keyword rules miss."""

import re
from typing import Protocol

from src.models import Call, Speaker, Status, Verdict, Violation, ViolationType


class Judge(Protocol):
    """Anything with this method can be a judge (a mock now, an LLM later)."""

    def assess(self, call: Call) -> Violation | None: ...


# Paraphrased violations the strict rules in Step 4 cannot see.
_PARAPHRASES = (
    (
        re.compile(r"know where you (live|work)|something unfortunate|make you pay", re.I),
        ViolationType.ABUSIVE_LANGUAGE,
    ),
    (
        re.compile(
            r"forget (about )?(the|your) (debt|loan|dues)"
            r"|no need to pay"
            r"|(don['’]?t|do not) have to pay"
            r"|write (it )?off",
            re.I,
        ),
        ViolationType.FALSE_PROMISE,
    ),
)

# Wording that is suspicious but often legitimate: judge looks, usually clears.
_GRAY_ONLY = re.compile(r"consequences", re.I)


def _agent_lines(call: Call) -> list[str]:
    return [t.text for t in call.transcript if t.speaker == Speaker.AGENT]


def needs_judge(call: Call) -> bool:
    """Cheap pre-filter: is anything in the agent's words worth a second look?"""
    for line in _agent_lines(call):
        if _GRAY_ONLY.search(line) or any(p.search(line) for p, _ in _PARAPHRASES):
            return True
    return False


class MockJudge:
    """Offline stand-in for an LLM judge. Deterministic, needs no API key."""

    def assess(self, call: Call) -> Violation | None:
        for line in _agent_lines(call):
            for pattern, vtype in _PARAPHRASES:
                if pattern.search(line):
                    return Violation(type=vtype, detail=f"judge flagged: {line!r}")
        return None  # "consequences" alone is a legitimate warning


def resolve(call: Call, verdict: Verdict, judge: Judge) -> Verdict:
    """Combine the engine's verdict with the judge's opinion, fail-safe."""
    if verdict.status == Status.FAIL:
        return verdict  # a hard violation is never overturned

    if verdict.status == Status.PASS and not needs_judge(call):
        return verdict  # clearly clean: don't spend a judge call

    try:
        violation = judge.assess(call)
    except Exception:
        return Verdict(
            call_id=verdict.call_id,
            status=Status.REVIEW,
            violations=verdict.violations,
        )

    if violation is not None:
        return Verdict(
            call_id=verdict.call_id,
            status=Status.FAIL,
            violations=verdict.violations + (violation,),
        )
    return verdict