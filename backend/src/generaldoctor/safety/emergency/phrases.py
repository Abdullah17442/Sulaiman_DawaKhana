"""A tiny, clinician-readable phrase grammar.

Phrases are written in normalised (lower-case, contraction-expanded) form:

    coughing|coughed up? blood       ->  "coughing blood", "coughed up blood", ...
    <num> years|year ago             ->  "5 years ago", "two years ago", ...

Syntax, per space-separated slot:
    a|b|c   any one of the listed words
    word?   optional slot (at least one slot must be required)
    <num>   a digit string or a quantity word (a, two, few, several, ...)
    ,       a literal comma token (used as a scope boundary)

Matching is exact and deterministic: no stemming, no fuzzy matching.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

from .text import fold

_WORD_RE = re.compile(r"^(?:[^\W_]+(?:\.[0-9]+)?|,)$")
_DIGITS_RE = re.compile(r"^\d+(?:\.\d+)?$")
NUM_PLACEHOLDER = "<num>"
QUANTITY_WORDS = frozenset(
    "a an one two three four five six seven eight nine ten eleven twelve "
    "fifteen twenty thirty forty fifty few several couple many some".split()
)


class PhraseSyntaxError(ValueError):
    """A rule phrase does not follow the phrase grammar."""


@dataclass(frozen=True)
class _Slot:
    words: frozenset[str]
    optional: bool
    is_num: bool

    def accepts(self, word: str) -> bool:
        if self.is_num:
            return word in QUANTITY_WORDS or bool(_DIGITS_RE.match(word))
        return word in self.words


@dataclass(frozen=True)
class Phrase:
    source: str
    slots: tuple[_Slot, ...]

    def match_at(self, words: Sequence[str], start: int) -> int | None:
        """Return the end index (exclusive) of the longest match at `start`."""
        return self._match(words, start, 0)

    def _match(self, words: Sequence[str], pos: int, slot_i: int) -> int | None:
        if slot_i == len(self.slots):
            return pos
        slot = self.slots[slot_i]
        best = None
        if pos < len(words) and slot.accepts(words[pos]):
            best = self._match(words, pos + 1, slot_i + 1)
        if slot.optional:
            skipped = self._match(words, pos, slot_i + 1)
            if skipped is not None and (best is None or skipped > best):
                best = skipped
        return best


@dataclass(frozen=True)
class PhraseMatch:
    start: int
    end: int
    source: str
    tag: str | None = None


def compile_phrase(text: str) -> Phrase:
    if not isinstance(text, str) or not text.strip():
        raise PhraseSyntaxError("phrase must be a non-empty string")
    slots = []
    for raw in text.split():
        optional = raw.endswith("?")
        body = raw[:-1] if optional else raw
        if body == NUM_PLACEHOLDER:
            slots.append(_Slot(frozenset(), optional, True))
            continue
        alternatives = []
        for alt in body.split("|"):
            if alt != alt.lower():
                raise PhraseSyntaxError(f"phrase words must be lower-case: {alt!r} in {text!r}")
            alt = fold(alt)
            if not _WORD_RE.match(alt):
                raise PhraseSyntaxError(f"invalid word {alt!r} in phrase {text!r}")
            alternatives.append(alt)
        slots.append(_Slot(frozenset(alternatives), optional, False))
    if all(s.optional for s in slots):
        raise PhraseSyntaxError(f"phrase {text!r} has no required word")
    return Phrase(text, tuple(slots))


class PhraseSet:
    """A set of phrases matched longest-first, left to right, without overlap.

    Entries are either phrase strings or (phrase, tag) pairs; the tag of the
    winning phrase is reported on the match.
    """

    def __init__(self, phrases: Iterable[str | tuple[str, str]]):
        compiled = []
        for entry in phrases:
            text, tag = (entry, None) if isinstance(entry, str) else entry
            compiled.append((compile_phrase(text), tag))
        self._entries = tuple(compiled)
        self.phrases = tuple(p for p, _ in compiled)

    def __len__(self) -> int:
        return len(self._entries)

    def find_all(self, words: Sequence[str]) -> list[PhraseMatch]:
        found: list[PhraseMatch] = []
        i = 0
        while i < len(words):
            best: PhraseMatch | None = None
            for phrase, tag in self._entries:
                end = phrase.match_at(words, i)
                if end is not None and end > i and (best is None or end > best.end):
                    best = PhraseMatch(i, end, phrase.source, tag)
            if best is None:
                i += 1
            else:
                found.append(best)
                i = best.end
        return found
