"""The engine: runs every rule on a call and produces one Verdict."""

from collections.abc import Callable, Sequence

from src.models import Call, Status, Verdict, Violation
from src.rules import abuse, disclosure, frequency, hours, privacy, promises

Rule = Callable[[Call], Violation | None]

# A tuple, so the order is fixed and violations are always reported
# in the same order. Adding a rule = adding one line here.
RULES: tuple[Rule, ...] = (
    hours.check,
    frequency.check,
    disclosure.check,
    privacy.check,
    abuse.check,
    promises.check,
)


def evaluate(call: Call, rules: Sequence[Rule] = RULES) -> Verdict:
    violations: list[Violation] = []
    rule_crashed = False

    for rule in rules:
        try:
            violation = rule(call)
        except Exception:
            # Fail safe: a broken rule must never turn into a silent PASS.
            rule_crashed = True
            continue
        if violation is not None:
            violations.append(violation)

    if violations:
        status = Status.FAIL
    elif rule_crashed:
        status = Status.REVIEW
    else:
        status = Status.PASS

    return Verdict(
        call_id=call.call_id,
        status=status,
        violations=tuple(violations),
    )