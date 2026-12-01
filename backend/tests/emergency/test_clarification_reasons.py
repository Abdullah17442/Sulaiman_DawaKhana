"""ER-11: positive, negated, historical and unclear statements are distinguishable."""

import json

import pytest

from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.models import EvaluationStatus as S
from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH, RuleConfigError, parse_ruleset


@pytest.fixture(scope="module")
def engine():
    return EmergencySafetyEngine()


def reasons(result, rule_id):
    return next(o.clarification_reasons for o in result.clarification_rules if o.rule_id == rule_id)


def test_three_chest_pain_statements_give_three_different_results(engine):
    present = engine.evaluate("I have chest pain")
    negated = engine.evaluate("I do not have chest pain")
    past = engine.evaluate("I had chest pain yesterday")
    assert negated.status is S.NO_MATCH
    assert reasons(present, "EMR-001")[0] == "severity_unknown"
    assert reasons(past, "EMR-001")[0] == "timing_unclear"
    assert present.message.message_id != past.message.message_id


@pytest.mark.parametrize("text, rule_id, reason", [
    ("I have chest pain", "EMR-001", "severity_unknown"),
    ("I feel faint", "EMR-003", "near_symptom"),
    ("I fainted yesterday", "EMR-003", "timing_unclear"),
    ("I fainted last year, today I feel off", "EMR-003", "timing_unclear"),
    ("My father experienced fainting", "EMR-003", "other_person"),
    ("I might have difficulty breathing", "EMR-002", "uncertain_wording"),
])
def test_each_clarification_carries_its_reason(engine, text, rule_id, reason):
    assert reasons(engine.evaluate(text), rule_id)[0] == reason


def test_reason_specific_message_names_the_symptom_and_keeps_safe_next_step(engine):
    msg = engine.evaluate("I fainted yesterday").message
    assert msg.message_id == "MSG-CLARIFY-TIMING:EMR-003"
    assert "fainting" in msg.text
    assert "seek urgent medical care now" in msg.text
    assert "{" not in msg.text


def test_other_person_clarification_addresses_the_helper(engine):
    msg = engine.evaluate("My father experienced fainting").message
    assert msg.message_id == "MSG-CLARIFY-OTHER:EMR-003"
    assert "someone else" in msg.text


def test_result_exposes_every_mention_classification(engine):
    d = engine.evaluate("I never coughed blood but I have chest pain").to_dict()
    assert {(m["concept"], m["assertion"]) for m in d["mentions"]} == {
        ("coughing_blood", "negated"), ("chest_pain", "affirmed")}
    assert d["clarificationRules"][0]["clarificationReasons"] == ["severity_unknown"]


@pytest.fixture
def raw():
    return json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))


def test_template_without_symptom_placeholder_is_invalid(raw):
    mid = raw["clarification_templates"]["timing_unclear"]
    raw["messages"][mid]["text"] = "Is this happening now?"
    with pytest.raises(RuleConfigError):
        parse_ruleset(raw)


def test_unknown_reason_in_templates_is_invalid(raw):
    raw["clarification_templates"]["vibes"] = raw["clarification_templates"]["timing_unclear"]
    with pytest.raises(RuleConfigError):
        parse_ruleset(raw)
