"""Fail-closed engine wrapper (Phase 2 section 6).

Whenever the engine cannot complete an evaluation it must return
ENGINE_UNAVAILABLE with the local generic urgent message and must withhold
explanations. It must never report NO_MATCH in that case, and never raise.
"""

import dataclasses
import json
import threading
import time
from datetime import datetime

import pytest

from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.messages import GENERIC_URGENT_MESSAGE
from generaldoctor.safety.emergency.models import EvaluationStatus as S, InputSource, SafetyInput
from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH, load_ruleset


def assert_fail_closed(result, reason):
    assert result.status is S.ENGINE_UNAVAILABLE
    assert result.status is not S.NO_MATCH
    assert result.failure_reason == reason
    assert result.message == GENERIC_URGENT_MESSAGE
    assert result.messages == (GENERIC_URGENT_MESSAGE,)
    assert result.explanations_allowed is False


# --- normal operation --------------------------------------------------------

def test_match_produces_urgent_message_and_full_record():
    result = EmergencySafetyEngine().evaluate("I have severe chest pain")
    assert result.status is S.MATCHED
    assert result.message.message_id == "MSG-URGENT-EMR-001"
    assert result.matched_rules[0].rule_id == "EMR-001"
    assert result.matched_rules[0].rule_version == "0.1.0"
    assert result.matched_rules[0].clinical_approval_status == "draft"
    assert result.rule_set_version == "0.1.0-draft"
    assert result.triggering_evidence[0].matched_text == "chest pain"
    assert result.input_sources == (InputSource.USER_MESSAGE,)
    assert datetime.fromisoformat(result.evaluated_at).tzinfo is not None
    assert result.explanations_allowed is False
    assert result.clinical_approval_status == "draft"


def test_no_match_only_after_successful_evaluation_allows_explanations():
    result = EmergencySafetyEngine().evaluate("Please explain my blood test report")
    assert result.status is S.NO_MATCH
    assert result.failure_reason is None
    assert result.message is None
    assert result.explanations_allowed is True


def test_clarification_withholds_explanations_and_gives_safe_next_step():
    result = EmergencySafetyEngine().evaluate("I might have difficulty breathing")
    assert result.status is S.NEEDS_CLARIFICATION
    assert result.message.kind == "clarification"
    assert result.explanations_allowed is False


def test_accepts_single_input_object_and_sequences():
    engine = EmergencySafetyEngine()
    one = engine.evaluate(SafetyInput("I fainted", InputSource.USER_ANSWER))
    many = engine.evaluate([SafetyInput("chest pain"), SafetyInput("short of breath", InputSource.REPORT_TEXT)])
    assert one.status is S.MATCHED and one.input_sources == (InputSource.USER_ANSWER,)
    assert "EMR-010" in {r.rule_id for r in many.matched_rules}


def test_result_serialises_to_the_documented_shape():
    d = EmergencySafetyEngine().evaluate("I am coughing blood").to_dict()
    for key in ("status", "matchedRules", "ruleVersion", "triggeringEvidence", "message", "evaluatedAt"):
        assert key in d
    assert d["status"] == "matched"
    assert d["matchedRules"][0]["ruleId"] == "EMR-005"
    json.dumps(d)  # fully JSON serialisable


# --- configuration failures ---------------------------------------------------

def test_missing_configuration_fails_closed(tmp_path):
    assert_fail_closed(EmergencySafetyEngine(tmp_path / "missing.json").evaluate("hello"), "config_missing")


def test_corrupted_configuration_fails_closed(tmp_path):
    p = tmp_path / "rules.json"
    p.write_text("{ this is not json", encoding="utf-8")
    assert_fail_closed(EmergencySafetyEngine(p).evaluate("hello"), "config_corrupt")


def test_incomplete_configuration_fails_closed(tmp_path):
    raw = json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))
    raw["rules"] = raw["rules"][:3]
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    assert_fail_closed(EmergencySafetyEngine(p).evaluate("hello"), "config_incomplete")


def test_configuration_that_cannot_detect_a_known_emergency_fails_self_test(tmp_path):
    raw = json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))
    raw["concepts"]["coughing_blood"]["phrases"] = ["xyzzy"]   # valid schema, useless content
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    assert_fail_closed(EmergencySafetyEngine(p).evaluate("hello"), "config_self_test_failed")


def test_ruleset_missing_messages_fails_closed():
    broken = dataclasses.replace(load_ruleset(), messages={})
    result = EmergencySafetyEngine(ruleset_loader=lambda: broken).evaluate("I fainted")
    assert result.status is S.ENGINE_UNAVAILABLE
    assert result.message == GENERIC_URGENT_MESSAGE


def test_loader_returning_wrong_type_fails_closed():
    result = EmergencySafetyEngine(ruleset_loader=lambda: {"not": "a ruleset"}).evaluate("hi")
    assert result.status is S.ENGINE_UNAVAILABLE


def test_loader_raising_unexpected_error_fails_closed():
    def boom():
        raise RuntimeError("disk on fire")
    assert_fail_closed(EmergencySafetyEngine(ruleset_loader=boom).evaluate("hi"), "config_unavailable")


# --- evaluation failures ------------------------------------------------------------

class _RaisingMatcher:
    def __init__(self, ruleset):
        self.calls = 0

    def evaluate(self, inputs):
        if any(i.source is not InputSource.SYSTEM_SELF_TEST for i in inputs):
            raise RuntimeError("rule evaluation failed")
        from generaldoctor.safety.emergency.matcher import RawTextMatcher
        return RawTextMatcher(load_ruleset()).evaluate(inputs)


def test_exception_during_evaluation_fails_closed():
    engine = EmergencySafetyEngine(matcher_factory=_RaisingMatcher)
    assert_fail_closed(engine.evaluate("I have severe chest pain"), "exception")


class _SlowMatcher(_RaisingMatcher):
    def evaluate(self, inputs):
        if any(i.source is not InputSource.SYSTEM_SELF_TEST for i in inputs):
            time.sleep(1.0)
        from generaldoctor.safety.emergency.matcher import RawTextMatcher
        return RawTextMatcher(load_ruleset()).evaluate(inputs)


def test_timeout_fails_closed_promptly():
    engine = EmergencySafetyEngine(matcher_factory=_SlowMatcher, timeout_seconds=0.05)
    engine.is_operational()
    t0 = time.monotonic()
    result = engine.evaluate("hello")
    assert time.monotonic() - t0 < 0.6
    assert_fail_closed(result, "timeout")


class _InconsistentMatcher(_RaisingMatcher):
    def evaluate(self, inputs):
        from generaldoctor.safety.emergency.matcher import RawTextMatcher
        report = RawTextMatcher(load_ruleset()).evaluate(inputs)
        if any(i.source is not InputSource.SYSTEM_SELF_TEST for i in inputs):
            return dataclasses.replace(report, status=S.MATCHED, matched=())
        return report


def test_result_that_cannot_be_determined_fails_closed():
    engine = EmergencySafetyEngine(matcher_factory=_InconsistentMatcher)
    assert_fail_closed(engine.evaluate("hello"), "inconsistent_result")


# --- malformed input ---------------------------------------------------------------

@pytest.mark.parametrize("bad", [None, 123, b"chest pain", ["chest pain"], {"text": "x"}, [], [SafetyInput(None)]])
def test_malformed_input_fails_closed(bad):
    assert_fail_closed(EmergencySafetyEngine().evaluate(bad), "invalid_input")


def test_empty_text_is_successfully_evaluated_as_no_match():
    assert EmergencySafetyEngine().evaluate("").status is S.NO_MATCH


def test_very_long_text_is_evaluated_not_truncated():
    text = "I feel fine. " * 2000 + "I am coughing blood"
    assert EmergencySafetyEngine(timeout_seconds=5).evaluate(text).status is S.MATCHED


# --- availability and retry ------------------------------------------------------------

def test_engine_becomes_operational_again_once_configuration_is_fixed(tmp_path):
    p = tmp_path / "rules.json"
    engine = EmergencySafetyEngine(p)
    assert engine.is_operational() is False
    assert engine.evaluate("I fainted").status is S.ENGINE_UNAVAILABLE
    p.write_bytes(DEFAULT_RULES_PATH.read_bytes())
    assert engine.is_operational() is True
    assert engine.evaluate("I fainted").status is S.MATCHED


def test_evaluate_is_safe_to_call_concurrently():
    engine = EmergencySafetyEngine()
    results = []
    threads = [threading.Thread(target=lambda: results.append(engine.evaluate("I fainted")))
               for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert [r.status for r in results] == [S.MATCHED] * 8
