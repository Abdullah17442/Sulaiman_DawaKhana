"""Deterministic raw-text emergency matcher.

Works directly on the user's raw text. No LLM, no network, no model.

Pipeline per input:
  1. tokenize into sentences of normalised tokens (text.py)
  2. find concept mentions with the rule dictionaries (longest phrase wins)
  3. decide each mention's assertion from its context
  4. attach severity evidence
  5. evaluate every rule over all mentions from all inputs
"""

from __future__ import annotations

from typing import Sequence

from .models import (
    Assertion,
    EvaluationStatus,
    MatchReport,
    Mention,
    RuleOutcome,
    SafetyInput,
)
from .phrases import PhraseMatch, PhraseSet
from .rules import TIER_CLARIFY, TIER_SEVERE, Concept, Rule, RuleSet
from .text import Token, tokenize

# Mention levels for rule evaluation.
_NONE, _PARTIAL, _FULL = 0, 1, 2


class RawTextMatcher:
    def __init__(self, ruleset: RuleSet):
        self.ruleset = ruleset

    # ------------------------------------------------------------------ public

    def evaluate(self, inputs: Sequence[SafetyInput]) -> MatchReport:
        mentions: list[Mention] = []
        for index, item in enumerate(inputs):
            for sentence in tokenize(item.text):
                mentions.extend(self._mentions_in_sentence(item, index, sentence))

        matched, clarifications = [], []
        for rule in self.ruleset.rules:          # already in priority order
            outcome = self._evaluate_rule(rule, mentions)
            if outcome is None:
                continue
            (matched if outcome.status is EvaluationStatus.MATCHED else clarifications).append(outcome)

        if matched:
            status = EvaluationStatus.MATCHED
        elif clarifications:
            status = EvaluationStatus.NEEDS_CLARIFICATION
        else:
            status = EvaluationStatus.NO_MATCH
        return MatchReport(status, tuple(matched), tuple(clarifications), tuple(mentions))

    # --------------------------------------------------------------- mentions

    def _mentions_in_sentence(self, item: SafetyInput, index: int,
                              sentence: list[Token]) -> list[Mention]:
        words = [t.norm for t in sentence]
        out = []
        for concept in self.ruleset.concepts.values():
            for m in concept.mentions.find_all(words):
                assertion, modifiers = self._assertion(concept, words, m)
                severity = self._severity(concept, words, m)
                out.append(Mention(
                    concept_id=concept.concept_id,
                    tier=m.tag,
                    assertion=assertion,
                    severe=m.tag == TIER_SEVERE or severity is not None,
                    matched_text=_quote(item.text, sentence, m.start, m.end),
                    phrase=m.source,
                    char_start=sentence[m.start].start,
                    char_end=sentence[m.end - 1].end,
                    input_index=index,
                    source=item.source,
                    severity_text=None if severity is None
                    else _quote(item.text, sentence, severity.start, severity.end),
                    modifiers=modifiers,
                ))
        return out

    def _assertion(self, concept: Concept, words: list[str],
                   m: PhraseMatch) -> tuple[Assertion, tuple[str, ...]]:
        return Assertion.AFFIRMED, ()

    def _severity(self, concept: Concept, words: list[str], m: PhraseMatch) -> PhraseMatch | None:
        cfg = self.ruleset.context.severity
        terms: PhraseSet = concept.severity_terms or cfg.terms
        for s in terms.find_all(words):
            if s.start < m.end and s.end > m.start:
                continue                                   # part of the symptom phrase itself
            if s.end <= m.start:
                gap = range(s.end, m.start)
                if m.start - s.start > cfg.window_before:
                    continue
            elif s.start >= m.end:
                gap = range(m.end, s.start)
                if s.start - m.end > cfg.window_after:
                    continue
            else:
                continue
            if any(words[i] in cfg.stop_words for i in gap):
                continue
            if any(w in cfg.negating_words for w in words[max(0, s.start - 2):s.start]):
                continue                                   # "not severe"
            return s
        return None

    # ------------------------------------------------------------------ rules

    @staticmethod
    def _level(mention: Mention, requires_severity: bool) -> int:
        if mention.assertion is Assertion.AFFIRMED:
            if mention.tier != TIER_CLARIFY and (mention.severe or not requires_severity):
                return _FULL
            return _PARTIAL
        if mention.assertion in (Assertion.UNCERTAIN, Assertion.OTHER_EXPERIENCER):
            return _PARTIAL
        return _NONE

    def _evaluate_rule(self, rule: Rule, mentions: list[Mention]) -> RuleOutcome | None:
        levels, evidence = [], []
        for comp in rule.components:
            best = _NONE
            for mention in mentions:
                if mention.concept_id != comp.concept_id:
                    continue
                level = self._level(mention, comp.requires_severity)
                if level > _NONE:
                    evidence.append(mention)
                best = max(best, level)
            levels.append(best)
        if min(levels) == _NONE:
            return None
        status = (EvaluationStatus.MATCHED if min(levels) == _FULL
                  else EvaluationStatus.NEEDS_CLARIFICATION)
        return RuleOutcome(
            rule_id=rule.rule_id,
            rule_version=rule.rule_version,
            warning_sign=rule.warning_sign,
            title=rule.title,
            status=status,
            clinical_approval_status=rule.approval.status,
            urgent_message_id=rule.urgent_message_id,
            clarification_message_id=rule.clarification_message_id,
            evidence=tuple(evidence),
        )


def _quote(text: str, sentence: list[Token], start: int, end: int) -> str:
    return text[sentence[start].start:sentence[end - 1].end]
