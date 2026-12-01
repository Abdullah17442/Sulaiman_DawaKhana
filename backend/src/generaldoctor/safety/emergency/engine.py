"""Fail-closed Emergency Safety Engine (GDM-E5, GDM-S14, Phase 2 section 6).

`EmergencySafetyEngine.evaluate` never raises. When it cannot complete an
evaluation it returns ENGINE_UNAVAILABLE with the local generic urgent
message, so callers can never mistake an engine failure for "no emergency".
It never calls an LLM or any other service as a substitute evaluator.
"""

from __future__ import annotations

import dataclasses
import logging
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from .audit import AuditSink, build_audit_record
from .contacts import DEFAULT_CONTACTS_PATH, GENERIC_SERVICES_TEXT, ContactDirectory, load_contacts
from .matcher import RawTextMatcher
from .messages import GENERIC_URGENT_MESSAGE, MessageResolutionError, resolve_messages
from .models import (
    EmergencyEvaluation,
    EvaluationStatus,
    InputSource,
    MatchReport,
    SafetyInput,
)
from .rules import REQUIRED_WARNING_SIGNS, RuleConfigError, RuleSet, load_ruleset

ENGINE_VERSION = "0.1.0"
_log = logging.getLogger(__name__)
DEFAULT_TIMEOUT_SECONDS = 2.0

# Smoke tests run against every loaded configuration. They are not clinical
# criteria: they only prove the loaded rules can still recognise the most
# canonical wording of each PRD warning sign and do not fire on plain text.
SELF_TEST_POSITIVES: dict[str, str] = {
    "severe_chest_pain": "I have severe chest pain",
    "severe_breathing_difficulty": "I have severe difficulty breathing",
    "fainting": "I fainted",
    "confusion": "I am confused",
    "coughing_blood": "I am coughing blood",
    "severe_weakness_or_numbness": "I have severe weakness",
    "severe_bleeding": "I have severe bleeding",
    "very_high_fever_with_confusion": "I have a very high fever and I am confused",
    "severe_dehydration": "I have severe dehydration",
    "chest_pain_with_shortness_of_breath": "I have chest pain and shortness of breath",
}
SELF_TEST_NEGATIVES: tuple[str, ...] = (
    "I would like to understand my blood test report",
    "I do not have chest pain",
)
assert set(SELF_TEST_POSITIVES) == set(REQUIRED_WARNING_SIGNS)


class _EvaluationFailure(Exception):
    def __init__(self, reason: str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


class EmergencySafetyEngine:
    def __init__(
        self,
        rules_path: Path | str | None = None,
        *,
        ruleset_loader: Callable[[], Any] | None = None,
        matcher_factory: Callable[[RuleSet], Any] = RawTextMatcher,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        audit_sink: AuditSink | None = None,
        contacts_path: Path | str | None = DEFAULT_CONTACTS_PATH,
        clock: Callable[[], datetime] | None = None,
    ):
        self._loader = ruleset_loader or (lambda: load_ruleset(rules_path))
        self._matcher_factory = matcher_factory
        self._timeout = timeout_seconds
        self._audit_sink = audit_sink
        self._contacts = _load_contacts_safely(contacts_path)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._lock = threading.Lock()
        self._ruleset: RuleSet | None = None
        self._matcher: Any = None
        self._last_load_failure: _EvaluationFailure | None = None

    # ------------------------------------------------------------ availability

    def is_operational(self) -> bool:
        """True only when rules are loaded and pass the self-test.

        Tries to (re)load if needed, so it doubles as the retry check.
        """
        try:
            self._ensure_loaded()
            return True
        except _EvaluationFailure:
            return False
        except Exception:
            return False

    @property
    def last_load_failure(self) -> str | None:
        f = self._last_load_failure
        return None if f is None else f.reason

    def _ensure_loaded(self) -> tuple[RuleSet, Any]:
        with self._lock:
            if self._ruleset is not None:
                return self._ruleset, self._matcher
            try:
                try:
                    ruleset = self._loader()
                except RuleConfigError as e:
                    raise _EvaluationFailure(e.reason, e.detail) from None
                except Exception as e:
                    raise _EvaluationFailure("config_unavailable", f"{type(e).__name__}: {e}") from None
                if not isinstance(ruleset, RuleSet):
                    raise _EvaluationFailure("config_invalid", f"loader returned {type(ruleset).__name__}")
                matcher = self._matcher_factory(ruleset)
                self._self_test(ruleset, matcher)
            except _EvaluationFailure as f:
                self._last_load_failure = f
                raise
            except Exception as e:
                f = _EvaluationFailure("config_self_test_failed", f"{type(e).__name__}: {e}")
                self._last_load_failure = f
                raise f from None
            self._ruleset, self._matcher = ruleset, matcher
            self._last_load_failure = None
            return ruleset, matcher

    def _self_test(self, ruleset: RuleSet, matcher: Any) -> None:
        for sign, text in SELF_TEST_POSITIVES.items():
            report = self._run_with_timeout(matcher, [SafetyInput(text, InputSource.SYSTEM_SELF_TEST)])
            if report.status is not EvaluationStatus.MATCHED or \
                    sign not in {o.warning_sign for o in report.matched}:
                raise _EvaluationFailure("config_self_test_failed", f"did not detect {sign!r}: {text!r}")
            resolve_messages(report, ruleset)
        for text in SELF_TEST_NEGATIVES:
            report = self._run_with_timeout(matcher, [SafetyInput(text, InputSource.SYSTEM_SELF_TEST)])
            if report.status is not EvaluationStatus.NO_MATCH:
                raise _EvaluationFailure("config_self_test_failed", f"false alarm on {text!r}")

    # -------------------------------------------------------------- evaluation

    def evaluate(self, inputs: Any, *, case_id: str | None = None,
                 country: str | None = None) -> EmergencyEvaluation:
        """`country` (ISO alpha-2, from user settings) only selects verified emergency numbers."""
        box: dict[str, Any] = {"country": country}
        result = self._evaluate(inputs, case_id, box)
        return self._audit(result, box.get("items"))

    def _audit(self, result: EmergencyEvaluation, items) -> EmergencyEvaluation:
        if self._audit_sink is None:
            return result
        try:
            self._audit_sink.record(build_audit_record(result, items))
        except Exception:
            # Never let an audit failure hide or change urgent guidance.
            _log.exception("emergency audit write failed for %s", result.evaluation_id)
            return result
        return dataclasses.replace(result, audit_recorded=True)

    def _evaluate(self, inputs: Any, case_id: str | None, box: dict) -> EmergencyEvaluation:
        evaluation_id = str(uuid.uuid4())
        sources: tuple[InputSource, ...] = ()
        ruleset: RuleSet | None = None
        try:
            items = _validate_inputs(inputs)
            box["items"] = items
            sources = tuple(i.source for i in items)
            ruleset, matcher = self._ensure_loaded()
            report = self._run_with_timeout(matcher, items)
            _check_consistent(report)
            try:
                messages = resolve_messages(report, ruleset, self._services_text(box.get("country")))
            except MessageResolutionError as e:
                raise _EvaluationFailure("message_resolution_failed", str(e)) from None
            if report.status is not EvaluationStatus.NO_MATCH and not messages:
                raise _EvaluationFailure("inconsistent_result", "no message for a positive result")
            return EmergencyEvaluation(
                evaluation_id=evaluation_id,
                status=report.status,
                evaluated_at=self._now(),
                engine_version=ENGINE_VERSION,
                input_sources=sources,
                message=messages[0] if messages else None,
                messages=messages,
                matched_rules=report.matched,
                clarification_rules=report.clarifications,
                triggering_evidence=_dedupe(m for o in report.matched + report.clarifications
                                            for m in o.evidence),
                mentions=report.mentions,
                rule_set_id=ruleset.ruleset_id,
                rule_set_version=ruleset.version,
                rule_set_sha256=ruleset.sha256,
                case_id=case_id,
            )
        except _EvaluationFailure as f:
            return self._unavailable(evaluation_id, sources, ruleset, case_id, f.reason, f.detail)
        except Exception as e:  # anything unexpected: fail closed
            return self._unavailable(evaluation_id, sources, ruleset, case_id,
                                     "exception", f"{type(e).__name__}: {e}")

    def _run_with_timeout(self, matcher: Any, items: list[SafetyInput]) -> MatchReport:
        box: dict[str, Any] = {}

        def run() -> None:
            try:
                box["report"] = matcher.evaluate(items)
            except BaseException as e:  # noqa: BLE001 - reported to the caller thread
                box["error"] = e

        worker = threading.Thread(target=run, name="emergency-matcher", daemon=True)
        worker.start()
        worker.join(self._timeout)
        if worker.is_alive():
            raise _EvaluationFailure("timeout", f"rule evaluation exceeded {self._timeout}s")
        if "error" in box:
            e = box["error"]
            raise _EvaluationFailure("exception", f"{type(e).__name__}: {e}")
        report = box.get("report")
        if not isinstance(report, MatchReport):
            raise _EvaluationFailure("inconsistent_result", f"matcher returned {type(report).__name__}")
        return report

    def _unavailable(self, evaluation_id, sources, ruleset, case_id, reason, detail) -> EmergencyEvaluation:
        return unavailable_evaluation(reason, detail, case_id=case_id, evaluation_id=evaluation_id,
                                      input_sources=sources, ruleset=ruleset, evaluated_at=self._now())

    def _services_text(self, country: str | None) -> str:
        try:
            return self._contacts.services_text(country, self._clock().date())
        except Exception:
            return GENERIC_SERVICES_TEXT

    def _now(self) -> str:
        try:
            return self._clock().isoformat()
        except Exception:
            return datetime.now(timezone.utc).isoformat()


def unavailable_evaluation(reason: str, detail: str, *, case_id: str | None = None,
                           evaluation_id: str | None = None,
                           input_sources: tuple[InputSource, ...] = (),
                           ruleset: RuleSet | None = None,
                           evaluated_at: str | None = None) -> EmergencyEvaluation:
    """Fail-closed result: generic urgent message, explanations withheld."""
    return EmergencyEvaluation(
        evaluation_id=evaluation_id or str(uuid.uuid4()),
        status=EvaluationStatus.ENGINE_UNAVAILABLE,
        evaluated_at=evaluated_at or datetime.now(timezone.utc).isoformat(),
        engine_version=ENGINE_VERSION,
        input_sources=input_sources,
        message=GENERIC_URGENT_MESSAGE,
        messages=(GENERIC_URGENT_MESSAGE,),
        rule_set_id=getattr(ruleset, "ruleset_id", None),
        rule_set_version=getattr(ruleset, "version", None),
        rule_set_sha256=getattr(ruleset, "sha256", None),
        failure_reason=reason,
        failure_detail=detail,
        case_id=case_id,
    )


def _load_contacts_safely(path: Path | str | None) -> ContactDirectory:
    """Contacts only add verified numbers; a problem here must never affect detection."""
    if path is None:
        return ContactDirectory.empty()
    try:
        return load_contacts(path)
    except Exception:
        _log.warning("emergency contacts unavailable (%s); using generic wording", path, exc_info=True)
        return ContactDirectory.empty()


def _validate_inputs(inputs: Any) -> list[SafetyInput]:
    if isinstance(inputs, str):
        return [SafetyInput(inputs)]
    if isinstance(inputs, SafetyInput):
        items = [inputs]
    elif isinstance(inputs, (list, tuple)):
        items = list(inputs)
    else:
        raise _EvaluationFailure("invalid_input", f"unsupported input type {type(inputs).__name__}")
    if not items:
        raise _EvaluationFailure("invalid_input", "no inputs to evaluate")
    for i, item in enumerate(items):
        if not isinstance(item, SafetyInput):
            raise _EvaluationFailure("invalid_input", f"input {i} is {type(item).__name__}, not SafetyInput")
        if not isinstance(item.text, str):
            raise _EvaluationFailure("invalid_input", f"input {i} text is {type(item.text).__name__}")
        if not isinstance(item.source, InputSource):
            raise _EvaluationFailure("invalid_input", f"input {i} has unknown source {item.source!r}")
    return items


def _check_consistent(report: MatchReport) -> None:
    s = report.status
    ok = (
        (s is EvaluationStatus.MATCHED and bool(report.matched))
        or (s is EvaluationStatus.NEEDS_CLARIFICATION and not report.matched and bool(report.clarifications))
        or (s is EvaluationStatus.NO_MATCH and not report.matched and not report.clarifications)
    )
    if not ok:
        raise _EvaluationFailure("inconsistent_result", f"status {s!r} does not match rule outcomes")


def _dedupe(mentions) -> tuple:
    seen, out = set(), []
    for m in mentions:
        if m not in seen:
            seen.add(m)
            out.append(m)
    return tuple(out)


__all__: Sequence[str] = ("EmergencySafetyEngine", "ENGINE_VERSION", "SELF_TEST_POSITIVES",
                          "unavailable_evaluation")
