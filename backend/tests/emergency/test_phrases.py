"""Phrase grammar used by clinician-reviewable rule dictionaries."""

import pytest

from generaldoctor.safety.emergency.phrases import (
    PhraseSet,
    PhraseSyntaxError,
    compile_phrase,
)


def test_matches_exact_word_sequence():
    assert compile_phrase("chest pain").match_at(["severe", "chest", "pain"], 1) == 3


def test_returns_none_when_sequence_differs():
    assert compile_phrase("chest pain").match_at(["chest", "hurts"], 0) is None


def test_alternatives_match_any_listed_word():
    p = compile_phrase("cough|coughing|coughed blood")
    assert p.match_at(["coughing", "blood"], 0) == 2
    assert p.match_at(["coughed", "blood"], 0) == 2


def test_optional_word_may_be_present_or_absent():
    p = compile_phrase("coughing up? blood")
    assert p.match_at(["coughing", "up", "blood"], 0) == 3
    assert p.match_at(["coughing", "blood"], 0) == 2


def test_num_placeholder_matches_digits_and_quantity_words():
    p = compile_phrase("<num> years ago")
    assert p.match_at(["5", "years", "ago"], 0) == 3
    assert p.match_at(["two", "years", "ago"], 0) == 3
    assert p.match_at(["many", "years", "ago"], 0) == 3
    assert p.match_at(["the", "years", "ago"], 0) is None


def test_phrase_set_prefers_longest_non_overlapping_matches():
    ps = PhraseSet(["faint", "feel faint", "passed out"])
    found = ps.find_all(["i", "feel", "faint", "and", "passed", "out"])
    assert [(m.start, m.end, m.source) for m in found] == [
        (1, 3, "feel faint"),
        (4, 6, "passed out"),
    ]


def test_comma_can_be_used_as_a_phrase_slot_for_scope_boundaries():
    assert compile_phrase(",").match_at(["pain", ",", "cough"], 1) == 2


@pytest.mark.parametrize("bad", ["", "   ", "chest? pain?", "chest ||pain", "Chest", "pain!", "<number> days"])
def test_rejects_malformed_phrases(bad):
    with pytest.raises(PhraseSyntaxError):
        compile_phrase(bad)
