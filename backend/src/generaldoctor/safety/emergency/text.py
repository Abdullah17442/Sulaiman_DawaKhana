"""Raw-text tokenisation for the emergency matcher.

Turns free text into sentences of normalised tokens. Every token keeps the
character span of the original text it came from, so evidence can always
quote exactly what the user wrote.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_TOKEN_RE = re.compile(
    r"(?P<num>\d+(?:\.\d+)?)"
    r"|(?P<word>[^\W_]+(?:'[^\W_]+)?)"
    r"|(?P<punct>[,;:.!?\n])"
)
_SENTENCE_BREAKS = frozenset({".", "!", "?", ";", "\n"})

# Same-length substitutions only, so character offsets stay valid.
_CHAR_FIXES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "`": "'"})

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
}
_SUFFIX_EXPANSIONS = {"'m": "am", "'re": "are", "'ve": "have", "'ll": "will", "'d": "would"}
_IS_CONTRACTING_WORDS = frozenset({"it", "he", "she", "that", "there", "what", "who", "here"})


@dataclass(frozen=True)
class Token:
    norm: str
    start: int
    end: int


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
        raw = m.group(0).lower()
        if m.lastgroup == "punct":
            if raw in _SENTENCE_BREAKS:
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
