"""Versioned emergency rule configuration: loading and validation."""

import copy
import json

import pytest

from generaldoctor.safety.emergency.phrases import PhraseSet
from generaldoctor.safety.emergency.rules import (
    DEFAULT_RULES_PATH,
    REQUIRED_WARNING_SIGNS,
    RuleConfigError,
    load_ruleset,
    parse_ruleset,
)


@pytest.fixture
def raw():
    return json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))


def reason(exc_info):
    return exc_info.value.reason


# --- the shipped configuration ---------------------------------------------

def test_default_ruleset_loads_with_a_version():
    rs = load_ruleset()
    assert rs.version
    assert len(rs.sha256) == 64


def test_default_ruleset_covers_all_ten_prd_warning_signs():
    rs = load_ruleset()
    assert {r.warning_sign for r in rs.rules} == set(REQUIRED_WARNING_SIGNS)
    assert len(REQUIRED_WARNING_SIGNS) == 10


def test_every_rule_has_urgent_and_clarification_messages():
    rs = load_ruleset()
    for rule in rs.rules:
        assert rs.messages[rule.urgent_message_id].kind == "urgent"
        assert rs.messages[rule.clarification_message_id].kind == "clarification"


def test_default_ruleset_is_marked_draft_until_clinical_sign_off():
    # No clinical approval has been obtained. Change this test only when a
    # named clinician has actually approved the rules.
    rs = load_ruleset()
    assert rs.approval.status == "draft"
    assert all(r.approval.status == "draft" for r in rs.rules)
    assert all(m.approval.status == "draft" for m in rs.messages.values())


# --- file-level failures ----------------------------------------------------

def test_missing_file_is_reported_as_config_missing(tmp_path):
    with pytest.raises(RuleConfigError) as e:
        load_ruleset(tmp_path / "nope.json")
    assert reason(e) == "config_missing"


def test_unparseable_json_is_reported_as_config_corrupt(tmp_path):
    p = tmp_path / "rules.json"
    p.write_text('{"rules": [', encoding="utf-8")
    with pytest.raises(RuleConfigError) as e:
        load_ruleset(p)
    assert reason(e) == "config_corrupt"


def test_non_utf8_bytes_are_reported_as_config_corrupt(tmp_path):
    p = tmp_path / "rules.json"
    p.write_bytes(b"\xff\xfe\x00garbage")
    with pytest.raises(RuleConfigError) as e:
        load_ruleset(p)
    assert reason(e) == "config_corrupt"


# --- structural validation -------------------------------------------------

def test_top_level_must_be_an_object():
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset([1, 2, 3])
    assert reason(e) == "config_invalid"


def test_missing_required_warning_sign_is_config_incomplete(raw):
    raw["rules"] = [r for r in raw["rules"] if r["warning_sign"] != "coughing_blood"]
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_incomplete"


def test_retired_rule_does_not_count_towards_coverage(raw):
    for r in raw["rules"]:
        if r["warning_sign"] == "fainting":
            r["clinical_approval"]["status"] = "retired"
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_incomplete"


def test_rule_referencing_unknown_concept_is_invalid(raw):
    raw["rules"][0]["logic"]["all_of"][0]["concept"] = "no_such_concept"
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_rule_referencing_unknown_message_is_invalid(raw):
    raw["rules"][0]["urgent_message_id"] = "MSG-DOES-NOT-EXIST"
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_duplicate_rule_ids_are_invalid(raw):
    raw["rules"].append(copy.deepcopy(raw["rules"][0]))
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_malformed_phrase_is_invalid(raw):
    raw["concepts"]["chest_pain"]["phrases"].append("Chest PAIN!!")
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_concept_with_no_phrases_is_invalid(raw):
    raw["concepts"]["fainting"]["phrases"] = []
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_empty_message_text_is_invalid(raw):
    first = next(iter(raw["messages"]))
    raw["messages"][first]["text"] = "   "
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_missing_context_category_is_invalid(raw):
    del raw["context"]["categories"]["negation"]
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


# --- approval honesty --------------------------------------------------------

def test_approved_rule_without_named_approver_is_invalid(raw):
    raw["rules"][0]["clinical_approval"] = {"status": "approved", "approved_by": None, "approved_at": None}
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_unknown_approval_status_is_invalid(raw):
    raw["rules"][0]["clinical_approval"]["status"] = "probably-fine"
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_ruleset_cannot_claim_approval_while_any_rule_is_draft(raw):
    raw["clinical_approval"] = {"status": "approved", "approved_by": "Dr X", "approved_at": "2026-12-01"}
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert reason(e) == "config_invalid"


def test_properly_approved_rule_is_accepted(raw):
    raw["rules"][0]["clinical_approval"] = {
        "status": "approved", "approved_by": "Dr Example (reviewer id 1)", "approved_at": "2026-12-01"}
    rs = parse_ruleset(raw)
    assert rs.rules[0].approval.status == "approved"


# --- phrase tags (needed for concept tiers) --------------------------------

def test_phrase_set_reports_the_tag_of_the_matched_phrase():
    ps = PhraseSet([("faint", "plain"), ("feel faint", "clarify")])
    assert [m.tag for m in ps.find_all(["i", "feel", "faint"])] == ["clarify"]
