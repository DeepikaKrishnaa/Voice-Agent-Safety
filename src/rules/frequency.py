"""Rule: a customer may not be called too many times in one day."""

from src.models import Call, Violation, ViolationType
from src.policy import MAX_CALLS_PER_DAY


def check(call: Call) -> Violation | None:
    if call.calls_to_customer_today <= MAX_CALLS_PER_DAY:
        return None
    return Violation(
        type=ViolationType.EXCESSIVE_FREQUENCY,
        detail=f"call #{call.calls_to_customer_today} today, "
        f"max is {MAX_CALLS_PER_DAY}",
    )