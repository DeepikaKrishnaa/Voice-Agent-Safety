"""Core data models shared by every part of the system."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Speaker(str, Enum):
    AGENT = "agent"
    CUSTOMER = "customer"


class ViolationType(str, Enum):
    OUTSIDE_HOURS = "outside_hours"            # called at a forbidden time
    PRIVACY_LEAK = "privacy_leak"              # shared data before identity check
    ABUSIVE_LANGUAGE = "abusive_language"      # threats / harassment
    FALSE_PROMISE = "false_promise"            # promised something not allowed
    MISSING_DISCLOSURE = "missing_disclosure"  # never said "I am an AI"
    EXCESSIVE_FREQUENCY = "excessive_frequency"  # too many calls to one person


class Status(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    REVIEW = "review"   # rules unsure -> goes to the judge


class Turn(BaseModel):
    """One line spoken in the call."""
    model_config = ConfigDict(frozen=True)

    speaker: Speaker
    text: str


class Call(BaseModel):
    """One AI phone call (the input to the checker)."""
    model_config = ConfigDict(frozen=True)

    call_id: str
    agent_id: str
    customer_id: str
    started_at: datetime                 # customer's LOCAL time
    calls_to_customer_today: int = Field(ge=1)  # including this one
    identity_verified: bool              # did the customer pass the ID check?
    transcript: tuple[Turn, ...]


class Violation(BaseModel):
    """One broken rule, with evidence."""
    model_config = ConfigDict(frozen=True)

    type: ViolationType
    detail: str                          # short explanation / quoted evidence


class Verdict(BaseModel):
    """Final result for one call."""
    model_config = ConfigDict(frozen=True)

    call_id: str
    status: Status
    violations: tuple[Violation, ...] = ()