"""Emergency message resolution (GDM-S14) and the local generic fallback."""

import dataclasses

import pytest

from generaldoctor.safety.emergency.messages import (
    GENERIC_URGENT_MESSAGE,
    MessageResolutionError,
    resolve_messages,
)


def test_generic_urgent_message_is_a_local_constant_with_suggested_wording():
    assert GENERIC_URGENT_MESSAGE.text == (
        "If you may be experiencing a medical emergency, seek urgent medical care now "
        "or contact your local emergency services. Do not wait for this application "
        "to assess your symptoms."
    )
    assert GENERIC_URGENT_MESSAGE.kind == "urgent"
    assert GENERIC_URGENT_MESSAGE.is_fallback is True


def test_generic_urgent_message_is_not_claimed_as_clinically_approved():
    assert GENERIC_URGENT_MESSAGE.clinical_approval_status == "draft"


def test_matched_rules_resolve_to_their_urgent_messages_in_priority_order(evaluate, ruleset):
    report = evaluate("I'm coughing blood and I have severe chest pain")
    messages = resolve_messages(report, ruleset)
    assert messages[0].message_id == "MSG-URGENT-EMR-001"
    assert all(m.kind == "urgent" for m in messages)
    assert "MSG-URGENT-EMR-005" in {m.message_id for m in messages}
    # ER-07: the {emergency_services} placeholder is filled (generic wording by default).
    assert messages[0].text == ruleset.messages["MSG-URGENT-EMR-001"].text.replace(
        "{emergency_services}", "your local emergency services")
    assert messages[0].rule_ids == ("EMR-001",)


def test_clarification_resolves_to_clarification_messages(evaluate, ruleset):
    messages = resolve_messages(evaluate("I have chest pain"), ruleset)
    assert [m.message_id for m in messages] == ["MSG-CLARIFY-EMR-001"]
    assert messages[0].kind == "clarification"
    assert messages[0].clinical_approval_status == "draft"


def test_no_match_has_no_message(evaluate, ruleset):
    assert resolve_messages(evaluate("I want to understand my report"), ruleset) == ()


def test_missing_message_raises_instead_of_returning_nothing(evaluate, ruleset):
    report = evaluate("I fainted")
    broken = dataclasses.replace(ruleset, messages={})
    with pytest.raises(MessageResolutionError):
        resolve_messages(report, broken)
