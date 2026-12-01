"""ER-04: emergencies reported about another person.

Product decision (gap review item 4, pending clinical confirmation): a
*current* emergency in another person returns matched, with a message
addressed to the person helping. Past-tense reports without a time marker
still ask; clearly historical ones do not trigger.
"""

import json

import pytest

from generaldoctor.safety.emergency.audit import InMemoryAuditSink
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.matcher import RawTextMatcher
from generaldoctor.safety.emergency.models import EvaluationStatus as S, SafetyInput
from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH, RuleConfigError, parse_ruleset

from .conftest import ids


@pytest.mark.parametrize("text, rule_id", [
    ("My husband collapsed and is unconscious", "EMR-003"),
    ("my son is coughing blood", "EMR-005"),
    ("my mother can't breathe", "EMR-002"),
    ("my mother fainted just now", "EMR-003"),
    ("my wife has severe chest pain", "EMR-001"),
])
def test_current_emergency_in_another_person_matches(evaluate, text, rule_id):
    assert rule_id in ids(evaluate(text).matched)


def test_third_person_match_uses_message_addressed_to_the_helper():
    result = EmergencySafetyEngine().evaluate("My husband collapsed and is unconscious")
    assert result.message.message_id == "MSG-URGENT-3P-EMR-003"
    assert result.matched_rules[0].experiencer == "other"


def test_users_own_match_keeps_first_person_message():
    result = EmergencySafetyEngine().evaluate("I fainted")
    assert result.message.message_id == "MSG-URGENT-EMR-003"
    assert result.matched_rules[0].experiencer == "self"


def test_past_tense_report_without_time_asks(evaluate):
    report = evaluate("My father experienced fainting")
    assert report.status is S.NEEDS_CLARIFICATION


@pytest.mark.parametrize("text", ["My father had chest pain years ago", "family history of fainting"])
def test_historical_symptoms_of_others_do_not_trigger(evaluate, text):
    assert evaluate(text).status is S.NO_MATCH


def test_other_person_severity_rules_still_apply(evaluate):
    assert evaluate("my wife has chest pain").status is S.NEEDS_CLARIFICATION


def test_audit_records_experiencer():
    sink = InMemoryAuditSink()
    EmergencySafetyEngine(audit_sink=sink).evaluate("my son is coughing blood")
    assert sink.records[0]["matchedRules"][0]["experiencer"] == "other"


@pytest.fixture
def raw():
    return json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))


def _with_policy(raw, policy):
    for r in raw["rules"]:
        if r["rule_id"] == "EMR-005":
            r["third_person_policy"] = policy
    return RawTextMatcher(parse_ruleset(raw))


def test_policy_clarify_asks_instead_of_matching(raw):
    report = _with_policy(raw, "clarify").evaluate([SafetyInput("my son is coughing blood")])
    assert report.status is S.NEEDS_CLARIFICATION


def test_policy_ignore_does_not_trigger(raw):
    report = _with_policy(raw, "ignore").evaluate([SafetyInput("my son is coughing blood")])
    assert report.status is S.NO_MATCH


def test_unknown_policy_is_invalid(raw):
    with pytest.raises(RuleConfigError):
        _with_policy(raw, "sometimes")


def test_match_policy_requires_a_third_person_message(raw):
    for r in raw["rules"]:
        r.pop("third_person_urgent_message_id", None)
    with pytest.raises(RuleConfigError):
        parse_ruleset(raw)
