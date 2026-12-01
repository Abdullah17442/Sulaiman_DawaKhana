"""Raw-text tokenisation for the emergency matcher.

Turns free text into sentences of normalised tokens. Every token keeps the
character span of the original text it came from, so evidence can always
quote exactly what the user wrote.

Handles English and Arabic-script (Urdu) text: Urdu diacritics and
zero-width joiners are dropped from the normalised form, interchangeable
Arabic/Urdu letter forms are unified, and Urdu/Arabic-Indic digits become
ASCII digits.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Arabic-script diacritics (harakat, superscript alef) and zero-width (non-)joiners.
_MARKS = "ً-ٰٟ‌‍"
_TOKEN_RE = re.compile(
    r"(?P<num>\d+(?:[.\u066B]\d+)?)"   # incl. Arabic decimal separator
    r"|(?P<word>[^\W_](?:[^\W_]|[" + _MARKS + r"])*(?:'[^\W_]+)?)"
    r"|(?P<punct>[,;:.!?\n۔؟،؛])"
)
# "." "!" "?" ";" newline, Urdu full stop, Arabic question mark, Arabic semicolon
_SENTENCE_BREAKS = frozenset({".", "!", "?", ";", "\n", "۔", "؟", "؛"})
_MARK_RE = re.compile("[" + _MARKS + "]")

# Same-length substitutions only, so character offsets stay valid.
_CHAR_FIXES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "`": "'"})

# Letter forms typed interchangeably in Urdu, folded to the Urdu form.
_LETTER_FOLD = str.maketrans({
    "ي": "ی", "ى": "ی",   # Arabic yeh, alef maksura -> Farsi yeh
    "ك": "ک",                       # Arabic kaf -> keheh
    "ه": "ہ", "ة": "ہ",   # Arabic heh, teh marbuta -> heh goal
    "\u060C": ",",                            # Arabic comma
    "\u066B": ".",                            # Arabic decimal separator
    **{chr(0x0660 + i): str(i) for i in range(10)},   # Arabic-Indic digits
    **{chr(0x06F0 + i): str(i) for i in range(10)},   # Extended Arabic-Indic (Urdu) digits
})

_WHOLE_WORD_EXPANSIONS = {
    "cannot": ("can", "not"),
    "cant": ("can", "not"),
    "wont": ("will", "not"),
    "dont": ("do", "not"),
    "doesnt": ("does", "not"),
    "didnt": ("did", "not"),
    "isnt": ("is", "not"),
    "arent": ("are", "not"),
    "wasnt": ("was", "not"),
    "werent": ("were", "not"),
    "havent": ("have", "not"),
    "hasnt": ("has", "not"),
    "hadnt": ("had", "not"),
    "couldnt": ("could", "not"),
    "shouldnt": ("should", "not"),
    "wouldnt": ("would", "not"),
    "im": ("i", "am"),
    "ive": ("i", "have"),
    "can't": ("can", "not"),
    "won't": ("will", "not"),
    "ain't": ("is", "not"),
    # Misspelled contractions expand exactly like the correct spelling.
    "cnat": ("can", "not"),
    "cna't": ("can", "not"),
}
_SUFFIX_EXPANSIONS = {"'m": "am", "'re": "are", "'ve": "have", "'ll": "will", "'d": "would"}
_IS_CONTRACTING_WORDS = frozenset({"it", "he", "she", "that", "there", "what", "who", "here"})


@dataclass(frozen=True)
class Token:
    norm: str
    start: int
    end: int


def fold(word: str) -> str:
    """Normalise one word: drop diacritics/ZWNJ, unify letter forms and digits, lower-case."""
    return _MARK_RE.sub("", word).translate(_LETTER_FOLD).lower()


def _expand(word: str) -> tuple[str, ...]:
    if word in _WHOLE_WORD_EXPANSIONS:
        return _WHOLE_WORD_EXPANSIONS[word]
    if word.endswith("n't"):
        return (word[:-3], "not")
    if "'" in word:
        base, _, suffix = word.partition("'")
        suffix = "'" + suffix
        if suffix in _SUFFIX_EXPANSIONS:
            return (base, _SUFFIX_EXPANSIONS[suffix])
        if suffix == "'s":
            return (base, "is") if base in _IS_CONTRACTING_WORDS else (base,)
        return (base, suffix[1:])
    return (word,)


def tokenize(text: str) -> list[list[Token]]:
    """Split text into sentences of normalised tokens (empty sentences dropped)."""
    cleaned = text.translate(_CHAR_FIXES)
    sentences: list[list[Token]] = []
    current: list[Token] = []
    for m in _TOKEN_RE.finditer(cleaned):
        raw = fold(m.group(0))
        if m.lastgroup == "punct":
            if m.group(0) in _SENTENCE_BREAKS:
                if current:
                    sentences.append(current)
                current = []
            else:
                current.append(Token(raw, m.start(), m.end()))
            continue
        for part in _expand(raw):
            if part:
                current.append(Token(part, m.start(), m.end()))
    if current:
        sentences.append(current)
    return sentences


def apply_spelling_variants(sentence: list[Token],
                            variants: dict[str, tuple[str, ...]]) -> list[Token]:
    """Replace known misspellings; replacement tokens keep the original span."""
    if not variants:
        return sentence
    out: list[Token] = []
    for t in sentence:
        replacement = variants.get(t.norm)
        if replacement is None:
            out.append(t)
        else:
            out.extend(Token(w, t.start, t.end) for w in replacement)
    return out
