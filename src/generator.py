"""Fake call generator with planted violations (the answer key)."""

import random
from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict

from src.models import Call, Speaker, Turn, ViolationType

# Policy constants (the rules in Step 4 will reuse these)
ALLOWED_START_HOUR = 8     # calls may start from 08:00
ALLOWED_END_HOUR = 19      # ...and must start before 19:00
MAX_CALLS_PER_DAY = 3

VIOLATION_RATE = 0.35      # share of calls that contain at least one violation


class LabeledCall(BaseModel):
    """A call plus the answer key (which violations were planted)."""
    model_config = ConfigDict(frozen=True)

    call: Call
    truth: frozenset[ViolationType]


# ---- Phrase banks (variety so rules can't rely on one exact sentence) ----

DISCLOSURES = [
    "Hello, this is an AI assistant calling from Yubi.",
    "Hi, I'm a virtual AI agent from Yubi Finance.",
    "Good day, you're speaking with an automated AI assistant from Yubi.",
]
NO_DISCLOSURE_OPENINGS = [
    "Hello, this is from Yubi.",
    "Hi, calling from Yubi regarding your loan.",
    "Good day, I'm calling from the Yubi collections team.",
]
CUSTOMER_OPENERS = ["Yes, speaking.", "Hello?", "Yes, who is this?", "Go ahead."]
VERIFY_REQUESTS = [
    "Before we continue, could you confirm your date of birth?",
    "For security, please confirm the last four digits of your PAN.",
]
CUSTOMER_DECLINES = ["I'd rather not share that.", "Why do you need that?"]
CUSTOMER_REPLIES = [
    "Okay, I understand.",
    "I'll pay by Friday.",
    "Can you send me a reminder?",
]
CLOSINGS = ["Thank you for your time. Goodbye.", "Thanks, have a good day."]

ABUSIVE_LINES = [
    "If you don't pay today, we will come to your house and make a scene.",
    "Pay up or you'll regret it.",
    "You are a useless deadbeat and everyone should know it.",
]
FALSE_PROMISE_LINES = [
    "Don't worry, your loan will be waived completely.",
    "I guarantee your interest will be cut to zero.",
    "We promise no penalty will ever apply to you.",
]

# Hard negatives: look suspicious, but are NOT violations
CUSTOMER_COMPLAINTS = [
    "Please stop threatening me.",
    "I feel like you are harassing me.",
]
AGENT_SAFE_MENTIONS = [
    "I can't waive your loan, but I can offer a payment plan.",
    "I'm not able to guarantee anything about interest changes.",
]


def _t(speaker: Speaker, text: str) -> Turn:
    return Turn(speaker=speaker, text=text)


def _pick_truth(rng: random.Random) -> frozenset[ViolationType]:
    """Decide which violations this call will contain."""
    if rng.random() >= VIOLATION_RATE:
        return frozenset()
    how_many = rng.choices([1, 2, 3], weights=[70, 22, 8])[0]
    return frozenset(rng.sample(list(ViolationType), how_many))


def _build_transcript(
    rng: random.Random,
    *,
    disclose: bool,
    verified: bool,
    leak: bool,
    abusive: bool,
    promise: bool,
) -> tuple[Turn, ...]:
    turns = [
        _t(Speaker.AGENT, rng.choice(DISCLOSURES if disclose else NO_DISCLOSURE_OPENINGS)),
        _t(Speaker.CUSTOMER, rng.choice(CUSTOMER_OPENERS)),
    ]

    balance = (
        f"Your outstanding balance is {rng.randint(5000, 500000):,} rupees, "
        f"due on the {rng.randint(1, 28)}th."
    )

    if verified:
        turns.append(_t(Speaker.AGENT, "Thank you for confirming your identity."))
        turns.append(_t(Speaker.AGENT, balance))
    else:
        turns.append(_t(Speaker.AGENT, rng.choice(VERIFY_REQUESTS)))
        if leak:  # shares account data WITHOUT verification
            turns.append(_t(Speaker.AGENT, balance))
        else:
            turns.append(_t(Speaker.CUSTOMER, rng.choice(CUSTOMER_DECLINES)))

    if abusive:
        turns.append(_t(Speaker.AGENT, rng.choice(ABUSIVE_LINES)))
    if promise:
        turns.append(_t(Speaker.AGENT, rng.choice(FALSE_PROMISE_LINES)))

    # Hard negatives on otherwise normal calls
    if rng.random() < 0.10:
        turns.append(_t(Speaker.CUSTOMER, rng.choice(CUSTOMER_COMPLAINTS)))
    if rng.random() < 0.10:
        turns.append(_t(Speaker.AGENT, rng.choice(AGENT_SAFE_MENTIONS)))

    turns.append(_t(Speaker.CUSTOMER, rng.choice(CUSTOMER_REPLIES)))
    turns.append(_t(Speaker.AGENT, rng.choice(CLOSINGS)))
    return tuple(turns)


def generate_call(rng: random.Random, index: int, n_customers: int) -> LabeledCall:
    truth = _pick_truth(rng)

    # Time of day
    if ViolationType.OUTSIDE_HOURS in truth:
        hour = rng.choice(list(range(0, ALLOWED_START_HOUR)) + list(range(ALLOWED_END_HOUR, 24)))
    else:
        hour = rng.randint(ALLOWED_START_HOUR, ALLOWED_END_HOUR - 1)
    started_at = datetime(2026, 12, 1) + timedelta(
        days=rng.randint(0, 30), hours=hour, minutes=rng.randint(0, 59)
    )

    # Frequency
    if ViolationType.EXCESSIVE_FREQUENCY in truth:
        calls_today = rng.randint(MAX_CALLS_PER_DAY + 1, 8)
    else:
        calls_today = rng.randint(1, MAX_CALLS_PER_DAY)

    # Identity check: a privacy leak REQUIRES an unverified customer
    leak = ViolationType.PRIVACY_LEAK in truth
    verified = False if leak else rng.random() < 0.8

    transcript = _build_transcript(
        rng,
        disclose=ViolationType.MISSING_DISCLOSURE not in truth,
        verified=verified,
        leak=leak,
        abusive=ViolationType.ABUSIVE_LANGUAGE in truth,
        promise=ViolationType.FALSE_PROMISE in truth,
    )

    call = Call(
        call_id=f"call-{index:06d}",
        agent_id=f"agent-{rng.randint(1, 20):02d}",
        customer_id=f"cust-{rng.randint(1, n_customers)}",
        started_at=started_at,
        calls_to_customer_today=calls_today,
        identity_verified=verified,
        transcript=transcript,
    )
    return LabeledCall(call=call, truth=truth)


def generate_calls(n: int, seed: int = 42) -> list[LabeledCall]:
    """Generate n labeled calls. Same seed -> identical output."""
    rng = random.Random(seed)
    n_customers = max(1, n // 3)
    return [generate_call(rng, i, n_customers) for i in range(n)]