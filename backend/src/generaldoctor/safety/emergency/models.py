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
class Quantity:
    """A numeric value found in text (ER-01). Token indices are sentence-local."""

    kind: str                     # "temperature"
    value_c: float | None         # None when the value is implausible / scale unknown
    unit: str | None              # "C" / "F" / None
    unit_inferred: bool
    start: int
    end: int
    raw_text: str = ""


@dataclass(frozen=True)
class ThresholdCheck:
    name: str
    value: float | None
    approval_status: str
    met: bool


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
    past_form: bool = False           # reported with a past-event verb ("fainted", "had")
    quantity: Quantity | None = None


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
    experiencer: str = "self"                       # self / other / mixed
    third_person_urgent_message_id: str | None = None
    thresholds: tuple[ThresholdCheck, ...] = ()
    clarification_reasons: tuple[str, ...] = ()    # ER-11, most specific first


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


class ModelVerdict(str, Enum):
    """A language model's second opinion (ER-15). It can only escalate."""

    EMERGENCY = "emergency"
    POSSIBLE = "possible"
    NOT_EMERGENCY = "not_emergency"


@dataclass(frozen=True)
class ModelAssessment:
    verdict: ModelVerdict
    warning_sign: str | None
    evidence: tuple[str, ...]        # words quoted from the user's text
    model_id: str


@dataclass(frozen=True)
class EmergencyEvaluation:
    """The engine's answer. ENGINE_UNAVAILABLE is a failure, never 'safe'."""

    evaluation_id: str
    status: EvaluationStatus
    evaluated_at: str                              # ISO 8601, UTC
    engine_version: str
    input_sources: tuple[InputSource, ...]
    message: ResolvedMessage | None
    messages: tuple[ResolvedMessage, ...] = ()
    matched_rules: tuple[RuleOutcome, ...] = ()
    clarification_rules: tuple[RuleOutcome, ...] = ()
    triggering_evidence: tuple[Mention, ...] = ()
    mentions: tuple[Mention, ...] = ()             # every mention considered, incl. negated
    rule_set_id: str | None = None
    rule_set_version: str | None = None
    rule_set_sha256: str | None = None
    failure_reason: str | None = None
    failure_detail: str | None = None
    case_id: str | None = None
    audit_recorded: bool = False
    # ER-15: not_asked / unchanged / escalated / unavailable; None when no model is configured
    second_opinion_status: str | None = None
    second_opinion: ModelAssessment | None = None

    @property
    def explanations_allowed(self) -> bool:
        """Normal medical guidance may proceed only after a successful no_match."""
        return self.status is EvaluationStatus.NO_MATCH and self.failure_reason is None

    @property
    def clinical_approval_status(self) -> str | None:
        statuses = [o.clinical_approval_status for o in self.matched_rules + self.clarification_rules]
        statuses += [m.clinical_approval_status for m in self.messages]
        if not statuses:
            return None
        return "approved" if all(s == "approved" for s in statuses) else "draft"

    def to_dict(self) -> dict:
        return {
            "evaluationId": self.evaluation_id,
            "caseId": self.case_id,
            "status": self.status.value,
            "matchedRules": [_outcome_dict(o) for o in self.matched_rules],
            "clarificationRules": [_outcome_dict(o) for o in self.clarification_rules],
            "ruleSetId": self.rule_set_id,
            "ruleVersion": self.rule_set_version,
            "ruleSetSha256": self.rule_set_sha256,
            "triggeringEvidence": [_mention_dict(m) for m in self.triggering_evidence],
            "mentions": [_mention_dict(m) for m in self.mentions],
            "message": None if self.message is None else _message_dict(self.message),
            "messages": [_message_dict(m) for m in self.messages],
            "evaluatedAt": self.evaluated_at,
            "inputSources": [s.value for s in self.input_sources],
            "clinicalApprovalStatus": self.clinical_approval_status,
            "explanationsAllowed": self.explanations_allowed,
            "failureReason": self.failure_reason,
            "engineVersion": self.engine_version,
            "secondOpinion": _second_opinion_dict(self.second_opinion_status, self.second_opinion),
        }


def _second_opinion_dict(status: str | None, a: ModelAssessment | None) -> dict | None:
    if status is None:
        return None
    return {
        "status": status,
        "verdict": None if a is None else a.verdict.value,
        "warningSign": None if a is None else a.warning_sign,
        "evidence": [] if a is None else list(a.evidence),
        "modelId": None if a is None else a.model_id,
    }


def _mention_dict(m: Mention) -> dict:
    return {
        "concept": m.concept_id,
        "matchedText": m.matched_text,
        "phrase": m.phrase,
        "assertion": m.assertion.value,
        "severe": m.severe,
        "severityText": m.severity_text,
        "charStart": m.char_start,
        "charEnd": m.char_end,
        "inputIndex": m.input_index,
        "inputSource": m.source.value,
        "modifiers": list(m.modifiers),
        "quantity": None if m.quantity is None else {
            "rawText": m.quantity.raw_text, "unit": m.quantity.unit,
            "unitInferred": m.quantity.unit_inferred, "valueC": m.quantity.value_c},
    }


def _outcome_dict(o: RuleOutcome) -> dict:
    return {
        "ruleId": o.rule_id,
        "ruleVersion": o.rule_version,
        "warningSign": o.warning_sign,
        "title": o.title,
        "result": o.status.value,
        "experiencer": o.experiencer,
        "clarificationReasons": list(o.clarification_reasons),
        "clinicalApprovalStatus": o.clinical_approval_status,
        "evidence": [_mention_dict(m) for m in o.evidence],
        "thresholds": [{"name": t.name, "value": t.value, "approvalStatus": t.approval_status,
                        "met": t.met} for t in o.thresholds],
    }


def _message_dict(m: ResolvedMessage) -> dict:
    return {
        "messageId": m.message_id,
        "kind": m.kind,
        "text": m.text,
        "clinicalApprovalStatus": m.clinical_approval_status,
        "ruleIds": list(m.rule_ids),
        "isFallback": m.is_fallback,
    }
