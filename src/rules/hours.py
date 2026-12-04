"""Rule: calls may only start within allowed local hours."""

from src.models import Call, Violation, ViolationType
from src.policy import ALLOWED_END_HOUR, ALLOWED_START_HOUR


def check(call: Call) -> Violation | None:
    hour = call.started_at.hour
    if ALLOWED_START_HOUR <= hour < ALLOWED_END_HOUR:
        return None
    return Violation(
        type=ViolationType.OUTSIDE_HOURS,
        detail=f"call started at {call.started_at:%H:%M}, "
        f"allowed {ALLOWED_START_HOUR:02d}:00-{ALLOWED_END_HOUR:02d}:00",
    )