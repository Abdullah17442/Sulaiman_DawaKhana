"""ER-10: combination logic (all_of, any_n_of, nesting).

Only the logic is implemented. No new clinical combinations are shipped;
these tests use fixture rules built from existing concepts.
"""

import json

import pytest

from generaldoctor.safety.emergency.matcher import RawTextMatcher
from generaldoctor.safety.emergency.models import EvaluationStatus as S, SafetyInput
from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH, RuleConfigError, parse_ruleset


def leaf(concept, severe=False):
    return {"concept": concept, "requires_severity": severe}


@pytest.fixture
def raw():
    return json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))


def with_rule(raw, logic):
    rule = dict(raw["rules"][0])
    rule.update({"rule_id": "TEST-COMBO", "warning_sign": "test_combo", "priority": 0, "logic": logic})
    raw["rules"].append(rule)
    return RawTextMatcher(parse_ruleset(raw))


def outcome(matcher, *texts):
    report = matcher.evaluate([SafetyInput(t) for t in texts])
    for o in report.matched + report.clarifications:
        if o.rule_id == "TEST-COMBO":
            return o.status
    return None


TWO_OF_THREE = {"any_n_of": {"n": 2, "of": [leaf("fever"), leaf("confusion"), leaf("fainting")]}}


def test_two_of_three_present_matches(raw):
    assert outcome(with_rule(raw, TWO_OF_THREE), "I have a fever and I fainted") is S.MATCHED


def test_all_three_present_matches(raw):
    assert outcome(with_rule(raw, TWO_OF_THREE), "fever, I fainted and I am confused") is S.MATCHED


def test_one_of_three_does_not_trigger_the_combination(raw):
    assert outcome(with_rule(raw, TWO_OF_THREE), "I have a fever") is None


def test_one_definite_and_one_uncertain_asks(raw):
    assert outcome(with_rule(raw, TWO_OF_THREE), "I have a fever. I might faint.") is S.NEEDS_CLARIFICATION


def test_components_combine_across_inputs(raw):
    assert outcome(with_rule(raw, TWO_OF_THREE), "I have a fever", "earlier I fainted") is S.MATCHED


def test_nested_groups(raw):
    logic = {"all_of": [leaf("chest_pain"),
                        {"any_n_of": {"n": 1, "of": [leaf("breathing_difficulty"), leaf("fainting")]}}]}
    m = with_rule(raw, logic)
    assert outcome(m, "I have chest pain and I fainted") is S.MATCHED
    assert outcome(m, "I have chest pain") is None


def test_severity_requirement_is_respected_inside_groups(raw):
    logic = {"any_n_of": {"n": 1, "of": [leaf("chest_pain", severe=True)]}}
    assert outcome(with_rule(raw, logic), "I have chest pain") is S.NEEDS_CLARIFICATION


@pytest.mark.parametrize("logic", [
    {"any_n_of": {"n": 0, "of": [leaf("fever")]}},
    {"any_n_of": {"n": 3, "of": [leaf("fever"), leaf("confusion")]}},
    {"any_n_of": {"n": 1, "of": []}},
    {"one_of": [leaf("fever")]},
    {"all_of": [{"any_n_of": {"n": 1, "of": [leaf("no_such_concept")]}}]},
])
def test_malformed_logic_is_invalid(raw, logic):
    with pytest.raises(RuleConfigError):
        with_rule(raw, logic)
