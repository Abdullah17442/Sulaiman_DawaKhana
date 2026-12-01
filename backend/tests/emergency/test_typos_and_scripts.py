"""ER-02: spelling variants and Urdu-script normalisation.

No Urdu/Roman Urdu *medical* lexicon is shipped yet (it needs native-speaker
and clinical review). These tests cover the engineering layer and use
fixture phrases only.
"""

import json

import pytest

from generaldoctor.safety.emergency.matcher import RawTextMatcher
from generaldoctor.safety.emergency.models import EvaluationStatus as S, SafetyInput
from generaldoctor.safety.emergency.phrases import compile_phrase
from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH, RuleConfigError, parse_ruleset
from generaldoctor.safety.emergency.text import tokenize

from .conftest import ids


def norms(text):
    return [t.norm for s in tokenize(text) for t in s]


# --- spelling variants (AC-02.4) ------------------------------------------------

@pytest.mark.parametrize("text, rule_id", [
    ("I cant breath", "EMR-002"),
    ("I can't breath", "EMR-002"),
    ("I cnat breathe", "EMR-002"),
    ("i am unable to breath", "EMR-002"),
    ("I faintd", "EMR-003"),
    ("Im coughin blood", "EMR-005"),
    ("I am bleding heavily", "EMR-007"),
])
def test_common_misspellings_reach_the_same_result_as_correct_spelling(evaluate, text, rule_id):
    assert rule_id in ids(evaluate(text).matched)


def test_misspelled_chest_pain_gets_same_status_as_correct_spelling(evaluate):
    assert evaluate("chest pian").status is evaluate("chest pain").status is S.NEEDS_CLARIFICATION


def test_short_of_breath_still_matches_after_breath_variants(evaluate):
    assert evaluate("I am short of breath").status is S.NEEDS_CLARIFICATION


def test_misspelled_negated_symptom_stays_negated(evaluate):
    assert evaluate("I never coughd blood").status is S.NO_MATCH


@pytest.fixture
def raw():
    return json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))


def test_spelling_variant_may_not_rewrite_a_context_cue_word(raw):
    raw["normalization"]["spelling_variants"]["no"] = "yes"
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert e.value.reason == "config_invalid"


def test_spelling_variant_may_not_produce_a_context_cue_word(raw):
    raw["normalization"]["spelling_variants"]["nevr"] = "never"
    with pytest.raises(RuleConfigError) as e:
        parse_ruleset(raw)
    assert e.value.reason == "config_invalid"


# --- Urdu-script normalisation ------------------------------------------------------

def test_arabic_and_urdu_letter_forms_fold_together():
    assert norms("سينے میں درد") == norms("سینے میں درد")      # ي vs ی
    assert norms("كمزوری") == norms("کمزوری")                  # ك vs ک


def test_diacritics_and_zero_width_non_joiner_are_ignored_but_offsets_kept():
    text = "دَرد‌ ہے"
    sentence = tokenize(text)[0]
    assert [t.norm for t in sentence] == ["درد", "ہے"]
    assert text[sentence[0].start:sentence[0].end] == "دَرد‌"


@pytest.mark.parametrize("digits", ["۱۰۴", "١٠٤"])
def test_urdu_and_arabic_indic_digits_become_ascii(digits):
    assert norms(f"bukhar {digits}") == ["bukhar", "104"]


def test_phrase_grammar_accepts_urdu_words_but_still_rejects_uppercase():
    assert compile_phrase("سینے میں درد").match_at(["سینے", "میں", "درد"], 0) == 3
    with pytest.raises(Exception):
        compile_phrase("Chest")


def test_fixture_urdu_phrase_matches_variant_spellings(raw):
    raw["concepts"]["chest_pain"]["phrases"].append("سینے میں درد")
    matcher = RawTextMatcher(parse_ruleset(raw))
    report = matcher.evaluate([SafetyInput("مجھے سينے ميں دَرد ہے")])
    assert "EMR-001" in ids(report.clarifications)
