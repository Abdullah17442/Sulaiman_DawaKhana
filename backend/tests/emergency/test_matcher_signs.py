"""Raw-text matcher: the ten PRD 6.5 warning signs, synonyms and rule logic."""

import pytest

from generaldoctor.safety.emergency.models import EvaluationStatus as S, InputSource

from .conftest import ids


@pytest.mark.parametrize("text, rule_id", [
    # 1. Severe chest pain
    ("I have severe chest pain", "EMR-001"),
    ("There is crushing pain in my chest", "EMR-001"),
    ("My chest pain is unbearable", "EMR-001"),
    ("the chest pain is really bad", "EMR-001"),
    ("severe pain in chest", "EMR-001"),
    ("it hurts in my chest really bad", "EMR-001"),
    ("Help, my chest hurts so bad and I cannot breathe", "EMR-001"),
    # 2. Severe breathing difficulty
    ("I can't breathe", "EMR-002"),
    ("severe shortness of breath", "EMR-002"),
    ("I am gasping for air", "EMR-002"),
    ("I can barely breathe", "EMR-002"),
    # 3. Fainting
    ("I fainted", "EMR-003"),
    ("I passed out at work", "EMR-003"),
    ("I lost consciousness", "EMR-003"),
    ("I blacked out in the kitchen", "EMR-003"),
    # 4. Confusion
    ("I feel confused", "EMR-004"),
    ("I am disoriented", "EMR-004"),
    ("I can't think straight", "EMR-004"),
    # 5. Coughing blood
    ("I am coughing blood", "EMR-005"),
    ("I'm coughing up blood", "EMR-005"),
    ("there is blood in my phlegm", "EMR-005"),
    ("I coughed up some blood this morning", "EMR-005"),
    # 6. Severe weakness or numbness
    ("I have severe weakness in my arm", "EMR-006"),
    ("I can't move my left arm", "EMR-006"),
    ("my face is drooping", "EMR-006"),
    ("one side of my body is numb", "EMR-006"),
    # 7. Severe bleeding
    ("I am bleeding heavily", "EMR-007"),
    ("the bleeding won't stop", "EMR-007"),
    ("there is a lot of blood", "EMR-007"),
    ("severe bleeding from a cut", "EMR-007"),
    # 8. Very high fever with confusion
    ("I have a very high fever and I am confused", "EMR-008"),
    # 9. Severe dehydration
    ("I am severely dehydrated", "EMR-009"),
    ("signs of severe dehydration", "EMR-009"),
    # 10. Chest pain with shortness of breath
    ("I have chest pain and shortness of breath", "EMR-010"),
    ("chest tightness and I'm short of breath", "EMR-010"),
])
def test_each_warning_sign_and_its_synonyms_match(evaluate, text, rule_id):
    report = evaluate(text)
    assert report.status is S.MATCHED
    assert rule_id in ids(report.matched)


def test_prd_example_matches_chest_pain_rules(evaluate):
    report = evaluate("I have severe chest pain and difficulty breathing.")
    assert report.status is S.MATCHED
    assert {"EMR-001", "EMR-010"} <= ids(report.matched)


@pytest.mark.parametrize("text, rule_id", [
    ("I have chest pain", "EMR-001"),
    ("I feel weak", "EMR-006"),
    ("I am bleeding", "EMR-007"),
    ("I am dehydrated", "EMR-009"),
    ("I am short of breath", "EMR-002"),
])
def test_symptom_without_required_severity_needs_clarification_not_no_match(evaluate, text, rule_id):
    report = evaluate(text)
    assert report.status is S.NEEDS_CLARIFICATION
    assert rule_id in ids(report.clarifications)


def test_near_fainting_needs_clarification(evaluate):
    report = evaluate("I feel faint")
    assert report.status is S.NEEDS_CLARIFICATION
    assert "EMR-003" in ids(report.clarifications)


def test_negated_severity_is_not_treated_as_severe(evaluate):
    report = evaluate("my chest pain is not severe")
    assert report.status is S.NEEDS_CLARIFICATION


def test_severity_does_not_jump_across_and_to_another_symptom(evaluate):
    report = evaluate("I have a severe headache and chest pain")
    assert "EMR-001" not in ids(report.matched)
    assert "EMR-001" in ids(report.clarifications)


def test_high_fever_alone_is_not_very_high_fever(evaluate):
    report = evaluate("high fever and I am confused")
    assert "EMR-008" in ids(report.clarifications)
    assert "EMR-004" in ids(report.matched)


def test_multiple_emergency_signs_are_all_reported(evaluate):
    report = evaluate("I fainted and now I am coughing blood")
    assert {"EMR-003", "EMR-005"} <= ids(report.matched)


def test_outcomes_are_ordered_by_rule_priority(evaluate):
    report = evaluate("I'm coughing blood and I have severe chest pain")
    assert report.matched[0].rule_id == "EMR-001"


def test_compound_rule_combines_information_across_inputs(evaluate):
    report = evaluate("I have chest pain", "I am also short of breath")
    assert "EMR-010" in ids(report.matched)


@pytest.mark.parametrize("text", ["", "   ", "Hello, I want to understand my lab report",
                                  "My HbA1c result was 6.1 percent"])
def test_text_without_warning_signs_is_no_match(evaluate, text):
    report = evaluate(text)
    assert report.status is S.NO_MATCH
    assert report.matched == () and report.clarifications == ()


def test_evidence_quotes_original_text_with_offsets_and_source(evaluate):
    text = "Since lunch: Severe CHEST pain"
    report = evaluate(text, source=InputSource.REPORT_TEXT)
    ev = next(m for o in report.matched if o.rule_id == "EMR-001" for m in o.evidence)
    assert ev.matched_text == "CHEST pain"
    assert text[ev.char_start:ev.char_end] == "CHEST pain"
    assert ev.severity_text == "Severe"
    assert ev.source is InputSource.REPORT_TEXT
    assert ev.input_index == 0
