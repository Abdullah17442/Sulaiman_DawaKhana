"""Safety gate: keep emergency checks ahead of explanations (GDM-S15).

Every orchestration step must pass through `SafetyGate.check` (or
`run_guarded`) at the checkpoints listed in `Checkpoint`. The gate
re-evaluates *all* information gathered for the case so far, so compound
signs spread across several messages or report details are caught.

Downstream work (medical search, Gemini, disease models, final
explanations, any guidance) runs only after a successful NO_MATCH. On an
emergency, a clarification, or any engine failure it is not called at all.

Model second opinion (ER-15): optionally, after the rules return no_match or
needs_clarification, the gate asks a `SecondOpinion` (e.g. Gemini, supplied
from outside this package). It can only escalate the result, never lower it.
A rule match or engine failure never waits for the model, and a model
failure, timeout or malformed answer leaves the rule result unchanged: the
rule engine stays the safety floor and never depends on the model.

This module imports nothing outside the safety package.
"""

from __future__ import annotations

import dataclasses
import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Generic, Protocol, Sequence, TypeVar

from .emergency.audit import AuditSink, build_second_opinion_record
from .emergency.engine import unavailable_evaluation
from .emergency.messages import GENERIC_URGENT_MESSAGE, MODEL_CLARIFICATION_MESSAGE
from .emergency.models import (
    EmergencyEvaluation,
    EvaluationStatus,
    InputSource,
    ModelAssessment,
    ModelVerdict,
    ResolvedMessage,
    SafetyInput,
)

_log = logging.getLogger(__name__)
T = TypeVar("T")

# Rule results a model second opinion may raise (ER-15). MATCHED and
# ENGINE_UNAVAILABLE are already as urgent as possible.
_ESCALATABLE = (EvaluationStatus.NO_MATCH, EvaluationStatus.NEEDS_CLARIFICATION)
DEFAULT_SECOND_OPINION_TIMEOUT = 4.0


class SecondOpinion(Protocol):
    """A model that judges whether the case may be an emergency (ER-15)."""

    def assess(self, inputs: Sequence[SafetyInput]) -> ModelAssessment: ...


class Checkpoint(str, Enum):
    FIRST_MESSAGE = "first_message"
    NEW_ANSWER = "new_answer"
    REPORT_DETAIL_EXTRACTED = "report_detail_extracted"
    REPORT_TEXT_EXTRACTED = "report_text_extracted"
    BEFORE_MEDICAL_SEARCH = "before_medical_search"
    BEFORE_LLM = "before_llm"
    BEFORE_DISEASE_MODEL = "before_disease_model"
    BEFORE_FINAL_EXPLANATION = "before_final_explanation"
    BEFORE_GUIDANCE = "before_guidance"


@dataclass
class CaseSafetyContext:
    """All safety-relevant text gathered for one case, in arrival order."""

    case_id: str
    inputs: list[SafetyInput] = field(default_factory=list)
    country: str | None = None     # ISO alpha-2 from user settings; selects verified numbers (ER-07)

    def add(self, text: str, source: InputSource, input_id: str | None = None) -> None:
        self.inputs.append(SafetyInput(text, source, input_id))


@dataclass(frozen=True)
class GateDecision:
    checkpoint: Checkpoint
    evaluation: EmergencyEvaluation
    proceed: bool                          # True only after a successful no_match
    user_message: ResolvedMessage | None   # show this before anything else
    retry_allowed: bool

    @property
    def status(self) -> EvaluationStatus:
        return self.evaluation.status


@dataclass(frozen=True)
class GuardedOutcome(Generic[T]):
    decision: GateDecision
    value: T | None = None
    service_error: Exception | None = None   # downstream failed after a no_match


class SafetyGate:
    def __init__(self, engine: Any, *, second_opinion: SecondOpinion | None = None,
                 second_opinion_timeout: float = DEFAULT_SECOND_OPINION_TIMEOUT,
                 audit_sink: AuditSink | None = None):
        self._engine = engine
        self._audit_sink = audit_sink
        self._second_opinion = second_opinion
        self._second_opinion_timeout = second_opinion_timeout

    def check(self, case: CaseSafetyContext, checkpoint: Checkpoint) -> GateDecision:
        try:
            if self._engine is None:
                raise RuntimeError("no emergency engine configured")
            kwargs = {"case_id": case.case_id}
            if case.country is not None:
                kwargs["country"] = case.country
            evaluation = self._engine.evaluate(list(case.inputs), **kwargs)
            if not isinstance(evaluation, EmergencyEvaluation):
                raise TypeError(f"engine returned {type(evaluation).__name__}")
        except Exception as e:
            _log.exception("emergency engine failed at %s", checkpoint.value)
            evaluation = unavailable_evaluation("engine_crashed", f"{type(e).__name__}: {e}",
                                                case_id=case.case_id)

        evaluation = self._with_second_opinion(case, evaluation)
        failed = evaluation.status is EvaluationStatus.ENGINE_UNAVAILABLE
        return GateDecision(
            checkpoint=checkpoint,
            evaluation=evaluation,
            proceed=evaluation.explanations_allowed,
            user_message=evaluation.message,
            retry_allowed=self.can_retry() if failed else True,
        )

    def _with_second_opinion(self, case: CaseSafetyContext,
                             evaluation: EmergencyEvaluation) -> EmergencyEvaluation:
        """ER-15: the model may escalate the rule result, never lower it."""
        if self._second_opinion is None:
            return evaluation
        if evaluation.status not in _ESCALATABLE:
            return dataclasses.replace(evaluation, second_opinion_status="not_asked")
        started = time.monotonic()
        result = self._combine(case, evaluation)
        self._audit_model(result, int((time.monotonic() - started) * 1000))
        return result

    def _audit_model(self, result: EmergencyEvaluation, latency_ms: int) -> None:
        if self._audit_sink is None:
            return
        try:
            self._audit_sink.record(build_second_opinion_record(result, latency_ms))
        except Exception:
            # Never let an audit failure hide or change urgent guidance.
            _log.exception("model second opinion audit failed for %s", result.evaluation_id)

    def _combine(self, case: CaseSafetyContext, evaluation: EmergencyEvaluation) -> EmergencyEvaluation:
        try:
            assessment = self._ask_model(list(case.inputs))
        except Exception as e:
            # The rule engine is the safety floor; a model outage never blocks guidance.
            _log.warning("model second opinion failed: %s: %s", type(e).__name__, e)
            return dataclasses.replace(evaluation, second_opinion_status="unavailable")
        recorded = {"second_opinion": assessment}
        if assessment.verdict is ModelVerdict.EMERGENCY:
            return dataclasses.replace(evaluation, status=EvaluationStatus.MATCHED,
                                       message=GENERIC_URGENT_MESSAGE,
                                       messages=(GENERIC_URGENT_MESSAGE,),
                                       second_opinion_status="escalated", **recorded)
        if assessment.verdict is ModelVerdict.POSSIBLE and evaluation.status is EvaluationStatus.NO_MATCH:
            return dataclasses.replace(evaluation, status=EvaluationStatus.NEEDS_CLARIFICATION,
                                       message=MODEL_CLARIFICATION_MESSAGE,
                                       messages=(MODEL_CLARIFICATION_MESSAGE,),
                                       second_opinion_status="escalated", **recorded)
        return dataclasses.replace(evaluation, second_opinion_status="unchanged", **recorded)

    def _ask_model(self, inputs: list[SafetyInput]) -> ModelAssessment:
        box: dict[str, Any] = {}

        def run() -> None:
            try:
                box["assessment"] = self._second_opinion.assess(inputs)
            except BaseException as e:  # noqa: BLE001 - reported to the caller thread
                box["error"] = e

        worker = threading.Thread(target=run, name="model-second-opinion", daemon=True)
        worker.start()
        worker.join(self._second_opinion_timeout)
        if worker.is_alive():
            raise TimeoutError(f"model second opinion exceeded {self._second_opinion_timeout}s")
        if "error" in box:
            raise box["error"]
        assessment = box.get("assessment")
        if not isinstance(assessment, ModelAssessment) or not isinstance(assessment.verdict, ModelVerdict):
            raise TypeError(f"model returned {type(assessment).__name__}, not a valid ModelAssessment")
        return assessment

    def can_retry(self) -> bool:
        """The user may retry only once the engine is operational again."""
        try:
            return bool(self._engine is not None and self._engine.is_operational())
        except Exception:
            return False

    def run_guarded(self, case: CaseSafetyContext, checkpoint: Checkpoint,
                    step: Callable[[], T]) -> GuardedOutcome[T]:
        decision = self.check(case, checkpoint)
        if not decision.proceed:
            return GuardedOutcome(decision)
        try:
            return GuardedOutcome(decision, value=step())
        except Exception as e:
            # A downstream outage is a service problem, never a safety verdict.
            _log.warning("downstream step failed at %s: %s", checkpoint.value, e)
            return GuardedOutcome(decision, service_error=e)
