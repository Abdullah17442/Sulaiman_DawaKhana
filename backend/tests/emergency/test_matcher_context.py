"""Raw-text matcher: negation, time, experiencer, uncertainty and exclusions.

Safety principle under test: context may only *downgrade* a mention when the
text is explicit (clear negation, clearly remote past, clearly not a symptom).
Anything ambiguous becomes needs_clarification - never a silent no_match.
"""

import pytest

from generaldoctor.safety.emergency.models import Assertion, EvaluationStatus as S

from .conftest import ids


def assertions(report, concept):
    return [m.assertion for m in report.mentions if m.concept_id == concept]


# --- negation ---------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "I never coughed blood",
    "I am not coughing blood",
    "I don't have chest pain",
    "No chest pain, no shortness of breath.",
    "I deny any chest pain",
    "my chest pain has gone",
    "the chest pain went away",
    "I have not fainted",
])
def test_explicitly_negated_symptoms_do_not_trigger(evaluate, text):
    assert evaluate(text).status is S.NO_MATCH


def test_coughing_blood_vs_never_coughed_blood(evaluate):
    assert evaluate("I am coughing blood").status is S.MATCHED
    assert evaluate("I never coughed blood").status is S.NO_MATCH


def test_negated_mention_is_recorded_with_its_negation_cue(evaluate):
    report = evaluate("I never coughed blood")
    [mention] = [m for m in report.mentions if m.concept_id == "coughing_blood"]
    assert mention.assertion is Assertion.NEGATED
    assert "negation:never" in mention.modifiers


def test_negation_scope_ends_at_but(evaluate):
    report = evaluate("No fever but I am coughing blood")
    assert "EMR-005" in ids(report.matched)


def test_negation_scope_ends_at_a_new_first_person_clause(evaluate):
    report = evaluate("No fever and I have been coughing blood")
    assert "EMR-005" in ids(report.matched)


def test_negation_does_not_reach_a_later_symptom_after_and(evaluate):
    report = evaluate("I have not been sleeping well and my chest pain is crushing")
    assert "EMR-001" in ids(report.matched)


def test_not_getting_better_is_not_a_negation(evaluate):
    report = evaluate("my chest pain is not getting better")
    assert report.status is S.NEEDS_CLARIFICATION


def test_cannot_stop_coughing_blood_is_affirmed(evaluate):
    assert "EMR-005" in ids(evaluate("I can't stop coughing blood").matched)


# --- past / temporal --------------------------------------------------------

@pytest.mark.parametrize("text", [
    "I had chest pain last year",
    "I fainted 5 years ago",
    "history of coughing blood",
    "When I was a child I fainted",
    "my father had chest pain years ago",
    "family history of severe chest pain",
])
def test_clearly_remote_past_symptoms_do_not_trigger(evaluate, text):
    assert evaluate(text).status is S.NO_MATCH


def test_past_and_current_chest_pain_in_one_sentence_matches(evaluate):
    report = evaluate("I had severe chest pain last year and I have severe chest pain now")
    assert "EMR-001" in ids(report.matched)


def test_current_marker_overrides_recent_past(evaluate):
    assert "EMR-003" in ids(evaluate("I fainted yesterday and again today").matched)


def test_minutes_ago_counts_as_current(evaluate):
    assert "EMR-003" in ids(evaluate("I fainted 20 minutes ago").matched)


@pytest.mark.parametrize("text", ["I fainted yesterday", "I coughed blood 3 days ago"])
def test_recent_but_unspecific_timing_needs_clarification(evaluate, text):
    assert evaluate(text).status is S.NEEDS_CLARIFICATION


def test_past_symptom_with_unrelated_current_marker_needs_clarification(evaluate):
    # "today I am fine" cannot be safely linked to the past mention
    assert evaluate("I fainted last year, today I feel off").status is S.NEEDS_CLARIFICATION


# --- experiencer --------------------------------------------------------------

def test_symptom_of_another_person_is_not_attributed_to_user(evaluate):
    report = evaluate("My father experienced fainting")
    assert report.matched == ()
    assert report.status is S.NEEDS_CLARIFICATION
    assert assertions(report, "fainting") == [Assertion.OTHER_EXPERIENCER]


def test_current_symptom_of_another_person_matches_per_er_04(evaluate):
    # Requirement changed by ER-04 (was: needs_clarification).
    assert "EMR-005" in ids(evaluate("My mother is coughing blood").matched)


def test_first_person_after_other_person_is_attributed_to_user(evaluate):
    assert "EMR-003" in ids(evaluate("My father says I fainted").matched)


def test_users_own_symptom_after_other_person_is_attributed_to_user(evaluate):
    assert "EMR-001" in ids(evaluate("my brother says my chest pain is crushing").matched)


# --- uncertainty ----------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "I might have difficulty breathing",
    "I think I am coughing blood",
    "What should I do if I faint?",
    "I'm not sure if I fainted",
    "I don't think I have chest pain",
])
def test_uncertain_or_hypothetical_symptoms_need_clarification(evaluate, text):
    report = evaluate(text)
    assert report.status is S.NEEDS_CLARIFICATION
    assert report.matched == ()


# --- non-symptom usage -------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "I am confused about my lab results",
    "I'm confused by the report",
    "I can't breathe through my nose",
    "There is a faint line on the test",
    "I have a weak signal here",
])
def test_non_symptom_usage_does_not_trigger(evaluate, text):
    assert evaluate(text).status is S.NO_MATCH


def test_confused_how_to_read_a_report_needs_clarification_not_emergency(evaluate):
    report = evaluate("I'm confused how to read this")
    assert report.status is S.NEEDS_CLARIFICATION


# --- conflicting statements ---------------------------------------------------------------

def test_conflicting_mentions_resolve_towards_safety(evaluate):
    report = evaluate("I am not coughing blood. Actually I am coughing blood.")
    assert "EMR-005" in ids(report.matched)
    assert set(assertions(report, "coughing_blood")) == {Assertion.NEGATED, Assertion.AFFIRMED}


def test_negated_sign_does_not_hide_a_different_affirmed_sign(evaluate):
    report = evaluate("I don't have severe chest pain but I am coughing blood")
    assert ids(report.matched) == {"EMR-005"}
