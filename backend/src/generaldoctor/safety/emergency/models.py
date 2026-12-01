"""Structured inputs and results of the emergency safety engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EvaluationStatus(str, Enum):
    MATCHED = "matched"
    NO_MATCH = "no_match"                       # only after a successful evaluation
    NEEDS_CLARIFICATION = "needs_clarification"
    ENGINE_UNAVAILABLE = "engine_unavailable"   # failure - never means "safe"


class InputSource(str, Enum):
    USER_MESSAGE = "user_message"
    USER_ANSWER = "user_answer"
    REPORT_TEXT = "report_text"          # full text after report extraction
    REPORT_DETAIL = "report_detail"      # a single newly extracted report detail
    STRUCTURED_INTAKE = "structured_intake"
    SYSTEM_SELF_TEST = "system_self_test"


class Assertion(str, Enum):
    """How a symptom mention relates to the user right now (ConText-style)."""

    AFFIRMED = "affirmed"
    NEGATED = "negated"
    HISTORICAL = "historical"
    OTHER_EXPERIENCER = "other_experiencer"
    UNCERTAIN = "uncertain"
    EXCLUDED = "excluded"                # non-symptom usage, e.g. "confused about"


@dataclass(frozen=True)
class SafetyInput:
    text: str
    source: InputSource = InputSource.USER_MESSAGE
    input_id: str | None = None


@dataclass(frozen=True)
class Mention:
    """One occurrence of a symptom concept in the raw text."""

    concept_id: str
    tier: str                    # plain / severe / clarify
    assertion: Assertion
    severe: bool
    matched_text: str            # verbatim from the original input
    phrase: str                  # the rule phrase that matched
    char_start: int
    char_end: int
    input_index: int
    source: InputSource
    severity_text: str | None = None
    modifiers: tuple[str, ...] = ()   # e.g. ("negation:never",)


@dataclass(frozen=True)
class RuleOutcome:
    rule_id: str
    rule_version: str
    warning_sign: str
    title: str
    status: EvaluationStatus          # MATCHED or NEEDS_CLARIFICATION
    clinical_approval_status: str
    urgent_message_id: str
    clarification_message_id: str
    evidence: tuple[Mention, ...]


@dataclass(frozen=True)
class ResolvedMessage:
    message_id: str
    kind: str                         # urgent / clarification
    text: str
    clinical_approval_status: str
    rule_ids: tuple[str, ...] = ()
    is_fallback: bool = False


@dataclass(frozen=True)
class MatchReport:
    """Pure matcher output (no messages, timestamps or audit)."""

    status: EvaluationStatus
    matched: tuple[RuleOutcome, ...]
    clarifications: tuple[RuleOutcome, ...]
    mentions: tuple[Mention, ...] = field(default=())
