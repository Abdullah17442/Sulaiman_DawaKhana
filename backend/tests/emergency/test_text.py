"""Raw-text normalisation used by the emergency matcher."""

from generaldoctor.safety.emergency.text import tokenize


def words(text):
    return [t.norm for s in tokenize(text) for t in s]


def test_lowercases_and_splits_words():
    assert words("Severe Chest PAIN") == ["severe", "chest", "pain"]


def test_expands_negative_contractions_into_separate_not_token():
    assert words("I can't breathe") == ["i", "can", "not", "breathe"]
    assert words("I cannot breathe") == ["i", "can", "not", "breathe"]
    assert words("it won't stop") == ["it", "will", "not", "stop"]
    assert words("I don't have it") == ["i", "do", "not", "have", "it"]
    assert words("I havent fainted") == ["i", "have", "not", "fainted"]


def test_treats_curly_apostrophes_like_straight_ones():
    assert words("I can’t breathe") == ["i", "can", "not", "breathe"]


def test_expands_subject_contractions():
    assert words("I'm confused") == ["i", "am", "confused"]
    assert words("I've fainted") == ["i", "have", "fainted"]


def test_splits_sentences_on_terminal_punctuation_and_newlines():
    sentences = tokenize("No chest pain. I fainted!\nWhy?")
    assert [[t.norm for t in s] for s in sentences] == [
        ["no", "chest", "pain"],
        ["i", "fainted"],
        ["why"],
    ]


def test_keeps_commas_as_tokens_for_scope_boundaries():
    assert words("pain, cough") == ["pain", ",", "cough"]


def test_keeps_decimal_numbers_whole():
    assert words("fever of 39.5 today") == ["fever", "of", "39.5", "today"]


def test_splits_hyphenated_words():
    assert words("light-headed") == ["light", "headed"]


def test_every_token_points_back_to_original_characters():
    text = "I CAN'T breathe"
    tokens = [t for s in tokenize(text) for t in s]
    assert [text[t.start:t.end] for t in tokens] == ["I", "CAN'T", "CAN'T", "breathe"]


def test_empty_and_whitespace_text_produce_no_sentences():
    assert tokenize("") == []
    assert tokenize("   \n\t ") == []
